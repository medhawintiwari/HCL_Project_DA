"""Standalone verification suite for cleaned HR CSV outputs (stdlib only)."""

from collections import Counter
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from clean import process_roster  # noqa: E402


def load_dataset(name: str) -> list[dict[str, str]]:
    """Read a CSV file from data/ into a list of dictionaries."""
    with (PROJECT_ROOT / "data" / f"{name}.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def verify_outputs() -> None:
    raw_rows = load_dataset("hr_raw")
    employees = load_dataset("employees")
    exceptions = load_dataset("exceptions")
    departments = load_dataset("departments")
    hiring = load_dataset("hiring")

    assert len(raw_rows) == 1271
    assert len(employees) == len({row["employee_id"] for row in employees}) == 1258
    assert len(raw_rows) == len(employees) + len(exceptions)
    assert Counter(item["reason"] for item in exceptions) == {
        "Duplicate ID": 8,
        "Future hire": 5,
    }

    latest_raw = {
        rec["employee_id"]: rec
        for rec in sorted(raw_rows, key=lambda rec: rec["updated_on"])
    }
    expected_ids = {
        emp_id
        for emp_id, rec in latest_raw.items()
        if rec["hire_date"] <= "2025-12-31"
    }
    assert expected_ids == {emp["employee_id"] for emp in employees}

    for emp in employees:
        src = latest_raw[emp["employee_id"]]
        salary = int(emp["annual_inr"])
        raw_digits = int("".join(ch for ch in src["annual_inr"] if ch.isdigit()))
        assert salary == raw_digits
        assert emp["department"] == src["department"].strip().title()
        assert emp["hire_date"] == src["hire_date"] <= "2025-12-31"
        assert int(emp["band_id"]) == min(5, max(1, salary // 300_000))

    assert sum(int(emp["annual_inr"]) for emp in employees) == 1_273_540_000

    assert len(departments) == 6
    for dept_row in departments:
        members = [emp for emp in employees if emp["department"] == dept_row["department"]]
        pays = [int(emp["annual_inr"]) for emp in members]
        headcount = len(members)
        payroll = sum(pays)
        expected_mean = (Decimal(payroll) / headcount).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        assert Decimal(dept_row["avg_inr"]) == expected_mean
        assert int(dept_row["payroll"]) == payroll
        assert int(dept_row["employees"]) == headcount

        sorted_pays = sorted(pays)
        expected_median = (sorted_pays[headcount // 2] + sorted_pays[(headcount - 1) // 2]) / 2
        assert int(dept_row["median_inr"]) == expected_median

        for emp in members:
            emp_pay = int(emp["annual_inr"])
            higher_salaries = [val for val in pays if val > emp_pay]
            assert int(emp["salary_rank"]) == len(higher_salaries) + 1
            assert int(emp["dense_rank"]) == len(set(higher_salaries)) + 1

        print(f"{dept_row['department']}: {payroll} / {headcount} = {expected_mean}")

    month_counts = Counter(emp["hire_date"][:7] for emp in employees)
    assert len(hiring) == 36
    assert month_counts == {row["month"]: int(row["hires"]) for row in hiring}
    assert month_counts.most_common(1) == [("2025-07", 68)]
    print("Yearly hires:", Counter(emp["hire_date"][:4] for emp in employees))

    dept_salary_pairs = Counter((emp["department"], emp["annual_inr"]) for emp in employees)
    tie_group_count = sum(1 for freq in dept_salary_pairs.values() if freq > 1)
    tied_staff_count = sum(freq for freq in dept_salary_pairs.values() if freq > 1)
    print(f"Tie groups: {tie_group_count} (affecting {tied_staff_count} employees)")

    boundary_cases = [
        dict(raw_rows[0], annual_inr=str(amount), employee_id=str(idx), hire_date="2025-12-31")
        for idx, amount in enumerate([599_999, 600_000, 900_000, 1_200_000, 1_500_000, 0])
    ]
    accepted, rejected, _ = process_roster(boundary_cases)
    assert [row["band_id"] for row in accepted] == [5, 4, 3, 2, 1]
    assert rejected[0]["reason"] == "Invalid record"

    print("PASS | Verified roster counts, department KPIs, monthly hiring, band edges, and ranks")


if __name__ == "__main__":
    verify_outputs()
