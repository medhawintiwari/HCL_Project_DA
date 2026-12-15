# HCL Project — Departmental Compensation & Hiring Analytics

## Author Details

- **Name:** Medhawin Tiwari
- **Roll Number:** 2500320100712
- **Branch / Section:** CSE21

## Project Summary

This data analytics project explores departmental payroll concentration, seasonal recruitment patterns, and tie-aware employee salary rankings across an educational organization.

The underlying dataset models a synthetic workforce roster in India with a snapshot cutoff of **31 December 2025**. Employee names, hiring dates, and annual compensation values are artificially generated solely for analytical demonstration and do not represent real-world pay benchmarks.

## Repository Layout

- `scripts/` — Python data cleaning (`clean.py`), SQL loader generator (`load_sql.py`), Power BI builder (`powerbi.py`), PDF generator (`report.py`), and HTML bundler (`build.py`)
- `sql/` — Oracle star-schema DDL, seed inserts, analytical views, and validation queries
- `web/` & `Dashboard.html` — Self-contained interactive offline web dashboard
- `powerbi/` — Power BI Desktop `.pbip` semantic model and three-page report
- `tests/` — Automated verification checks for CSV integrity, SQL views, Power BI bindings, and browser UI

## Getting Started

Open [Dashboard.html](Dashboard.html) directly in any modern browser to explore the offline dashboard (Overview, Salary ranks, and Data quality views), filter by department, hire year, period, or salary band, and export filtered results to CSV.

## Preview

![Workforce compensation and hiring overview dashboard](docs/overview.png)
