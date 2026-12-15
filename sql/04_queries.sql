-- Reporting and data-integrity verification queries against the analytics views.

-- 1. Department compensation summary ordered from highest to lowest mean salary.
SELECT
    department,
    employees,
    payroll,
    avg_inr,
    median_inr
FROM v_department_pay
ORDER BY avg_inr DESC;

-- 2. Top three compensation tiers per department (inclusive of all salary ties).
SELECT
    department,
    employee_id,
    employee_name,
    annual_inr,
    salary_rank,
    dense_salary_rank
FROM v_employee_ranks
WHERE dense_salary_rank <= 3
ORDER BY
    department ASC,
    annual_inr DESC,
    employee_id ASC;

-- 3. Organization-wide monthly hiring cadence.
SELECT
    month_start,
    SUM(hires) AS hires
FROM v_hiring
GROUP BY month_start
ORDER BY month_start;

-- 4. Annual hiring breakdown by department.
SELECT
    department,
    hire_year,
    SUM(hires) AS hires
FROM v_hiring
GROUP BY
    department,
    hire_year
ORDER BY
    department,
    hire_year;

-- 5. Headcount distribution across salary bands within each department.
SELECT
    department,
    salary_band,
    employees,
    ROUND(
        100 * employees / NULLIF(SUM(employees) OVER (PARTITION BY department), 0),
        1
    ) AS pct
FROM v_band_mix
ORDER BY
    department,
    band_id;

-- 6. Integrity check: confirm every employee falls inside assigned band limits (expects zero rows).
SELECT
    emp.employee_id
FROM fact_employee emp
INNER JOIN dim_band band
    ON emp.band_id = band.band_id
WHERE emp.annual_inr < band.lower_inr
   OR emp.annual_inr >= band.upper_inr;

-- 7. Arithmetic cross-check comparing manual payroll/headcount mean against view avg_inr.
SELECT
    department,
    payroll,
    employees,
    ROUND(payroll / NULLIF(employees, 0), 2) AS manual_avg,
    avg_inr,
    ROUND(payroll / NULLIF(employees, 0), 2) - avg_inr AS difference
FROM v_department_pay
ORDER BY department;
