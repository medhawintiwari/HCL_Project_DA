"""Execute Oracle DDL, seed inserts, views, and checks in DuckDB for local SQL verification."""

import csv
from datetime import date
from pathlib import Path
import re

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def read_sql_file(prefix: str) -> str:
    """Locate and read sql/<prefix>*.sql."""
    match = next((PROJECT_ROOT / "sql").glob(f"{prefix}*.sql"))
    return match.read_text(encoding="utf-8")


def load_csv(name: str) -> list[dict[str, str]]:
    """Read a CSV file from data/ into dictionaries."""
    with (PROJECT_ROOT / "data" / f"{name}.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def verify_sql_pipeline() -> None:
    conn = duckdb.connect()

    ddl_script = read_sql_file("01")
    ddl_script = re.sub(r"VARCHAR2\(\d+\s+CHAR\)", "VARCHAR", ddl_script)
    ddl_script = re.sub(r"NUMBER\(\d+\)", "BIGINT", ddl_script)
    ddl_script = re.sub(
        r"TRUNC\(\s*hire_date\s*,\s*'MM'\s*\)",
        "date_trunc('month', hire_date)",
        ddl_script,
    )

    conn.execute(ddl_script)
    conn.execute("BEGIN;\n" + read_sql_file("02"))
    conn.execute(read_sql_file("03"))

    last_rows = []
    for statement in read_sql_file("04").split(";"):
        trimmed = statement.strip()
        if not trimmed:
            continue
        last_rows = conn.execute(trimmed).fetchall()
        if "expects zero rows" in trimmed:
            assert not last_rows, f"Integrity query returned unexpected rows: {last_rows}"

    assert all(row[-1] == 0 for row in last_rows)

    db_ranks = conn.execute(
        "SELECT employee_id, salary_rank, dense_salary_rank "
        "FROM v_employee_ranks ORDER BY employee_id"
    ).fetchall()
    expected_ranks = sorted(
        (emp["employee_id"], int(emp["salary_rank"]), int(emp["dense_rank"]))
        for emp in load_csv("employees")
    )
    assert db_ranks == expected_ranks

    db_depts = conn.execute("SELECT * FROM v_department_pay ORDER BY department").fetchall()
    expected_depts = [
        (d["department"], int(d["employees"]), int(d["payroll"]), float(d["avg_inr"]), int(d["median_inr"]))
        for d in load_csv("departments")
    ]
    assert db_depts == expected_depts

    db_hiring = conn.execute(
        "SELECT month_start, SUM(hires) FROM v_hiring GROUP BY month_start ORDER BY month_start"
    ).fetchall()
    expected_hiring = [
        (date.fromisoformat(f"{row['month']}-01"), int(row["hires"]))
        for row in load_csv("hiring")
    ]
    assert db_hiring == expected_hiring

    assert conn.execute("SELECT SUM(employees) FROM v_band_mix").fetchone()[0] == 1258
    print("PASS | Verified SQL load, 4 views, 7 queries, ranks, department KPIs, and monthly totals (DuckDB)")


if __name__ == "__main__":
    verify_sql_pipeline()
