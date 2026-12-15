"""Synthetic HR dataset generator for offline demonstration and testing."""

from calendar import monthrange
import csv
from datetime import date, timedelta
from pathlib import Path
import random


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_UPDATE_DATE = "2025-12-01"
STALE_UPDATE_DATE = "2025-11-01"

DEPARTMENT_SPECS = [
    ("Engineering", 24, 144, ("Software Engineer", "Data Engineer")),
    ("Academics", 26, 92, ("Instructor", "Curriculum Designer")),
    ("Sales", 17, 83, ("Admissions Advisor", "Account Executive")),
    ("Operations", 15, 76, ("Program Coordinator", "Student Advisor")),
    ("Marketing", 10, 104, ("Growth Analyst", "Content Strategist")),
    ("Human Resources", 8, 96, ("HR Partner", "Recruiter")),
]

# Monthly intake targets from Jan 2023 through Dec 2025 (seasonal peak in July).
MONTHLY_HEADCOUNT = [
    19, 23, 18, 27, 33, 30, 44, 37, 26, 28, 25, 18,
    25, 30, 25, 34, 40, 36, 54, 44, 33, 37, 29, 24,
    34, 39, 31, 43, 52, 46, 68, 57, 40, 48, 36, 25,
]

GIVEN_NAMES = (
    "Aditi Dev Aanya Rishi Nisha Aman Neha Kabir Varun Fatima Isha Rhea "
    "Saira Rohan Nikhil Tanya Meera Tara Sara Arjun Vani Madhav Anil Riya "
    "Preeti Aditya Ajay Shreya Anjali Karan Shivani Jai Sahil Dhruv Diya "
    "Saanvi Vihaan Ved Arya Myra Arnav Aarav Noor Alia Atharv Priya Naina "
    "Farah Pooja Ashish"
).split()

FAMILY_NAMES = (
    "Mehta Kapoor Sethi Jain Sharma Reddy Das Menon Iyer Nair Rao Khan "
    "Patel Singh Bansal Gupta Malhotra Shah Roy Joshi Thakur Kulkarni "
    "Agarwal Verma Kumar Mishra Chandra Desai Ali Pillai Sen Bose Paul "
    "Ghosh Bhat Anand Bedi Saxena Dutta Yadav Nanda Naidu Thomas Kapoor "
    "Gill Pandey Prasad Kaur"
).split()

TIER_WEIGHTS = [18, 49, 25, 8]
TIER_LABELS = ["Junior ", "", "Senior ", "Lead "]
TIER_MULTIPLIERS = [0.59, 0.88, 1.26, 1.68]


def create_sample_csv(seed: int = 304) -> Path:
    """Build a deterministic synthetic HR snapshot CSV under data/hr_raw.csv."""
    generator = random.Random(seed)
    full_names = sorted({f"{first} {last}" for first in GIVEN_NAMES for last in FAMILY_NAMES})
    generator.shuffle(full_names)

    dept_weights = [spec[1] for spec in DEPARTMENT_SPECS]
    records: list[list[str]] = []

    for month_idx, target_count in enumerate(MONTHLY_HEADCOUNT):
        year = 2023 + (month_idx // 12)
        month = (month_idx % 12) + 1
        days_in_month = monthrange(year, month)[1]

        for _ in range(target_count):
            emp_seq = len(records) + 1
            dept_name, _, base_pay, title_pair = generator.choices(
                DEPARTMENT_SPECS, weights=dept_weights
            )[0]
            join_date = date(year, month, generator.randint(1, days_in_month))
            tier_idx = generator.choices([0, 1, 2, 3], weights=TIER_WEIGHTS)[0]
            role_title = TIER_LABELS[tier_idx] + generator.choice(title_pair)
            annual_pay = round(
                base_pay * TIER_MULTIPLIERS[tier_idx] * generator.uniform(0.82, 1.18)
            ) * 10000

            records.append([
                f"E{emp_seq:04d}",
                full_names.pop(),
                dept_name,
                role_title,
                join_date.isoformat(),
                str(annual_pay),
                SNAPSHOT_UPDATE_DATE,
            ])

    generator.shuffle(records)

    # Inject realistic formatting noise (whitespace/case on department, INR prefix on salary).
    for idx, rec in enumerate(records):
        if idx % 27 == 0:
            rec[2] = f" {rec[2].upper()} "
        if idx % 31 == 0:
            rec[5] = f"INR {int(rec[5]):,}"

    # Inject 8 older duplicate entries so deduplication logic can be exercised.
    for idx in range(8):
        duplicate_row = records[idx].copy()
        if idx < 3:
            duplicate_row[5] = str(600000 + idx * 50000)
        duplicate_row[6] = STALE_UPDATE_DATE
        records.append(duplicate_row)

    # Inject 5 post-cutoff future hires to validate date filtering.
    for idx in range(5):
        future_date = date(2026, 1, 12) + timedelta(days=13 * idx)
        records.append([
            f"F{idx + 1:04d}",
            full_names.pop(),
            "Sales",
            "Admissions Advisor",
            future_date.isoformat(),
            "620000",
            SNAPSHOT_UPDATE_DATE,
        ])

    generator.shuffle(records)

    output_path = PROJECT_ROOT / "data" / "hr_raw.csv"
    columns = [
        "employee_id",
        "employee_name",
        "department",
        "job_title",
        "hire_date",
        "annual_inr",
        "updated_on",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        csv_writer = csv.writer(handle)
        csv_writer.writerow(columns)
        csv_writer.writerows(records)

    return output_path


if __name__ == "__main__":
    create_sample_csv()
