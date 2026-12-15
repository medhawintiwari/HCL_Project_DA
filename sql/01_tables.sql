-- Schema DDL for Oracle HR compensation and hiring analytics.
-- Intended for initial execution in an empty target schema.

CREATE TABLE dim_department (
    department_id NUMBER(2) PRIMARY KEY,
    department    VARCHAR2(60 CHAR) NOT NULL UNIQUE
);

CREATE TABLE dim_band (
    band_id     NUMBER(2) PRIMARY KEY,
    salary_band VARCHAR2(40 CHAR) NOT NULL UNIQUE,
    lower_inr   NUMBER(12) NOT NULL,
    upper_inr   NUMBER(12),
    CONSTRAINT chk_band_bounds CHECK (
        lower_inr >= 0
        AND (upper_inr IS NULL OR lower_inr < upper_inr)
    )
);

CREATE TABLE dim_month (
    month_start  DATE PRIMARY KEY,
    hire_year    NUMBER(4) NOT NULL,
    hire_quarter NUMBER(1) NOT NULL CONSTRAINT chk_quarter_range CHECK (hire_quarter BETWEEN 1 AND 4),
    month_no     NUMBER(2) NOT NULL CONSTRAINT chk_month_range CHECK (month_no BETWEEN 1 AND 12)
);

CREATE TABLE fact_employee (
    employee_id   VARCHAR2(16 CHAR) PRIMARY KEY,
    employee_name VARCHAR2(90 CHAR) NOT NULL,
    job_title     VARCHAR2(90 CHAR) NOT NULL,
    department_id NUMBER(2) NOT NULL REFERENCES dim_department (department_id),
    band_id       NUMBER(2) NOT NULL REFERENCES dim_band (band_id),
    month_start   DATE NOT NULL REFERENCES dim_month (month_start),
    hire_date     DATE NOT NULL CONSTRAINT chk_hire_cutoff CHECK (hire_date <= DATE '2025-12-31'),
    annual_inr    NUMBER(12) NOT NULL CONSTRAINT chk_positive_pay CHECK (annual_inr > 0),
    CONSTRAINT chk_month_alignment CHECK (month_start = TRUNC(hire_date, 'MM'))
);
