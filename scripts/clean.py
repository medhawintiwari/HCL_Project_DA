"""Clean and validate raw HR records, compute departmental salary ranks, and export CSVs."""

from collections import Counter, defaultdict
import csv
from datetime import date
from pathlib import Path
import re
from statistics import median
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
CUTOFF_DATE = date(2025, 12, 31)

SALARY_BANDS = [
    "Under ₹6L",
    "₹6L – <₹9L",
    "₹9L – <₹12L",
    "₹12L – <₹15L",
    "₹15L and above",
]
BAND_THRESHOLDS = (600_000, 900_000, 1_200_000, 1_500_000)
VALID_DEPARTMENTS = (
    "Academics",
    "Engineering",
    "Human Resources",
    "Marketing",
    "Operations",
    "Sales",
)

# Compatibility aliases for downstream build scripts.
ROOT = ROOT_DIR
DATA = DATA_DIR
BANDS = SALARY_BANDS
TEAMS = list(VALID_DEPARTMENTS)


def write_csv(dataset_name: str, records: list[dict[str, Any]], headers: list[str] | None = None) -> None:
    """Persist a list of dictionaries to data/<dataset_name>.csv in UTF-8."""
    target = DATA_DIR / f"{dataset_name}.csv"
    column_names = headers or list(records[0].keys())
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=column_names)
        writer.writeheader()
        writer.writerows(records)


def parse_employee_row(raw_row: dict[str, str]) -> dict[str, Any]:
    """Standardize field formatting and validate business constraints on a raw record."""
    cleaned: dict[str, Any] = {col: val.strip() for col, val in raw_row.items()}
    cleaned["employee_id"] = cleaned["employee_id"].upper()
    cleaned["department"] = cleaned["department"].title()

    salary_digits = re.sub(r"^INR\s*", "", cleaned["annual_inr"].replace(",", ""), flags=re.IGNORECASE)
    cleaned["annual_inr"] = int(salary_digits)

    for date_col in ("hire_date", "updated_on"):
        cleaned[date_col] = date.fromisoformat(cleaned[date_col]).isoformat()

    has_empty_field = not all(cleaned.values())
    invalid_pay = cleaned["annual_inr"] <= 0
    unknown_dept = cleaned["department"] not in VALID_DEPARTMENTS
    update_after_cutoff = date.fromisoformat(cleaned["updated_on"]) > CUTOFF_DATE

    if has_empty_field or invalid_pay or unknown_dept or update_after_cutoff:
        raise ValueError("Record failed validation checks")

    return cleaned


def assign_band(annual_salary: int) -> tuple[int, str]:
    """Map an annual INR amount to its 1-based band index and display label."""
    tier = 1 + sum(1 for threshold in BAND_THRESHOLDS if annual_salary >= threshold)
    return tier, SALARY_BANDS[tier - 1]


def process_roster(raw_records: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Deduplicate, filter, band, and rank employee records; return clean rows, audit log, and summaries."""
    latest_by_id: dict[str, tuple[int, dict[str, Any]]] = {}
    excluded_rows: list[dict[str, Any]] = []

    def log_exclusion(line_num: int, record: dict[str, Any], reason: str) -> None:
        excluded_rows.append({
            "source_line": line_num,
            "employee_id": record["employee_id"],
            "reason": reason,
            "hire_date": record["hire_date"],
            "updated_on": record["updated_on"],
        })

    for line_num, raw_entry in enumerate(raw_records, start=2):
        try:
            normalized = parse_employee_row(raw_entry)
        except (ValueError, TypeError, AttributeError):
            log_exclusion(line_num, raw_entry, "Invalid record")
            continue

        emp_id = normalized["employee_id"]
        if emp_id in latest_by_id:
            prev_line, prev_record = latest_by_id[emp_id]
            # Keep the newer updated_on date; on identical dates, the later CSV line supersedes.
            if prev_record["updated_on"] > normalized["updated_on"]:
                log_exclusion(line_num, normalized, "Duplicate ID")
                continue
            log_exclusion(prev_line, prev_record, "Duplicate ID")
        latest_by_id[emp_id] = (line_num, normalized)

    dept_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cutoff_iso = CUTOFF_DATE.isoformat()

    for line_num, record in latest_by_id.values():
        if record["hire_date"] > cutoff_iso:
            log_exclusion(line_num, record, "Future hire")
            continue

        record.pop("updated_on", None)
        band_num, band_label = assign_band(record["annual_inr"])
        record["band_id"] = band_num
        record["salary_band"] = band_label
        dept_groups[record["department"]].append(record)

    final_employees: list[dict[str, Any]] = []
    dept_summaries: list[dict[str, Any]] = []

    for dept_name, members in sorted(dept_groups.items()):
        members.sort(key=lambda emp: (-emp["annual_inr"], emp["employee_id"]))

        prev_salary: int | None = None
        current_dense_rank = 0
        current_rank = 0

        for position, emp in enumerate(members, start=1):
            if emp["annual_inr"] != prev_salary:
                current_rank = position
                current_dense_rank += 1
                prev_salary = emp["annual_inr"]
            emp["salary_rank"] = current_rank
            emp["dense_rank"] = current_dense_rank

        final_employees.extend(members)
        salaries = [emp["annual_inr"] for emp in members]
        headcount = len(salaries)
        total_payroll = sum(salaries)

        dept_summaries.append({
            "department": dept_name,
            "employees": headcount,
            "payroll": total_payroll,
            "avg_inr": f"{total_payroll / headcount:.2f}",
            "median_inr": int(median(salaries)),
        })

    excluded_rows.sort(key=lambda item: item["source_line"])
    return final_employees, excluded_rows, dept_summaries


# Preserve clean() entry point name for test compatibility.
clean = process_roster


def execute_pipeline() -> None:
    """Read data/hr_raw.csv and regenerate all cleaned CSV outputs."""
    raw_path = DATA_DIR / "hr_raw.csv"
    with raw_path.open(encoding="utf-8-sig") as handle:
        source_rows = list(csv.DictReader(handle))

    employees, audit_items, dept_stats = process_roster(source_rows)

    write_csv("employees", employees)
    write_csv(
        "exceptions",
        audit_items,
        ["source_line", "employee_id", "reason", "hire_date", "updated_on"],
    )
    write_csv("departments", dept_stats)

    monthly_counts = Counter(emp["hire_date"][:7] for emp in employees)
    first_year = int(min(monthly_counts)[:4])
    last_ym = CUTOFF_DATE.isoformat()[:7]

    hiring_series = [
        {"month": ym, "hires": monthly_counts[ym]}
        for yr in range(first_year, CUTOFF_DATE.year + 1)
        for mo in range(1, 13)
        if (ym := f"{yr}-{mo:02d}") <= last_ym
    ]
    write_csv("hiring", hiring_series)

    total_pay = sum(emp["annual_inr"] for emp in employees)
    print(
        f"Processed {len(source_rows)} raw rows -> "
        f"{len(employees)} employees, {len(audit_items)} excluded, "
        f"total payroll {total_pay:,} INR"
    )


run = execute_pipeline


if __name__ == "__main__":
    execute_pipeline()
