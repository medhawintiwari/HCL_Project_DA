"""Emit portable SQL INSERT statements from the cleaned CSV datasets."""

from build import load_csv
from clean import ROOT, TEAMS


BAND_LABELS = ("Under 6L", "6L to <9L", "9L to <12L", "12L to <15L", "15L and above")
BAND_LIMITS = (0, 600_000, 900_000, 1_200_000, 1_500_000, "NULL")


def sql_literal(text: str) -> str:
    """Escape single quotes for safe SQL string literal generation."""
    return "'" + text.replace("'", "''") + "'"


def generate_seed_script() -> None:
    """Build sql/02_load.sql targeting the star-schema tables defined in 01_tables.sql."""
    lines = [
        "-- Auto-generated from data/employees.csv and data/hiring.csv.",
        "-- Execute in an empty schema after running 01_tables.sql.",
    ]

    for dept_id, dept_name in enumerate(TEAMS, start=1):
        lines.append(
            f"INSERT INTO dim_department (department_id, department) "
            f"VALUES ({dept_id}, {sql_literal(dept_name)});"
        )

    for band_idx, label in enumerate(BAND_LABELS, start=1):
        low_val = BAND_LIMITS[band_idx - 1]
        high_val = BAND_LIMITS[band_idx]
        lines.append(
            f"INSERT INTO dim_band (band_id, salary_band, lower_inr, upper_inr) "
            f"VALUES ({band_idx}, '{label}', {low_val}, {high_val});"
        )

    for month_row in load_csv("hiring"):
        ym = month_row["month"]
        yr, mo = map(int, ym.split("-"))
        qtr = (mo + 2) // 3
        lines.append(
            f"INSERT INTO dim_month (month_start, hire_year, hire_quarter, month_no) "
            f"VALUES (DATE '{ym}-01', {yr}, {qtr}, {mo});"
        )

    dept_lookup = {name: idx for idx, name in enumerate(TEAMS, start=1)}
    for emp in load_csv("employees"):
        hire_iso = emp["hire_date"]
        emp_id = sql_literal(emp["employee_id"])
        emp_name = sql_literal(emp["employee_name"])
        role = sql_literal(emp["job_title"])
        dept_fk = dept_lookup[emp["department"]]
        band_fk = emp["band_id"]
        month_fk = f"DATE '{hire_iso[:7]}-01'"
        hire_dt = f"DATE '{hire_iso}'"
        salary = int(emp["annual_inr"])

        lines.append(
            "INSERT INTO fact_employee "
            "(employee_id, employee_name, job_title, department_id, band_id, month_start, hire_date, annual_inr) "
            f"VALUES ({emp_id}, {emp_name}, {role}, {dept_fk}, {band_fk}, {month_fk}, {hire_dt}, {salary});"
        )

    lines.extend(["COMMIT;", ""])
    (ROOT / "sql" / "02_load.sql").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    generate_seed_script()
