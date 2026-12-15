-- Analytical views for departmental pay summaries, hiring trends, and salary ranks.
-- Salary ties are broken solely by salary; employee_id is used only for deterministic display sorting.

CREATE OR REPLACE VIEW v_employee_ranks AS
SELECT
    emp.employee_id,
    emp.employee_name,
    dept.department,
    emp.job_title,
    emp.hire_date,
    emp.month_start,
    band.salary_band,
    emp.annual_inr,
    RANK() OVER (
        PARTITION BY emp.department_id
        ORDER BY emp.annual_inr DESC
    ) AS salary_rank,
    DENSE_RANK() OVER (
        PARTITION BY emp.department_id
        ORDER BY emp.annual_inr DESC
    ) AS dense_salary_rank
FROM fact_employee emp
INNER JOIN dim_department dept
    ON dept.department_id = emp.department_id
INNER JOIN dim_band band
    ON band.band_id = emp.band_id;

CREATE OR REPLACE VIEW v_department_pay AS
SELECT
    dept.department,
    COUNT(emp.employee_id) AS employees,
    SUM(emp.annual_inr) AS payroll,
    ROUND(AVG(emp.annual_inr), 2) AS avg_inr,
    MEDIAN(emp.annual_inr) AS median_inr
FROM dim_department dept
LEFT JOIN fact_employee emp
    ON emp.department_id = dept.department_id
GROUP BY
    dept.department;

CREATE OR REPLACE VIEW v_hiring AS
SELECT
    cal.month_start,
    cal.hire_year,
    cal.hire_quarter,
    dept.department,
    COUNT(emp.employee_id) AS hires
FROM dim_month cal
CROSS JOIN dim_department dept
LEFT JOIN fact_employee emp
    ON emp.month_start = cal.month_start
   AND emp.department_id = dept.department_id
GROUP BY
    cal.month_start,
    cal.hire_year,
    cal.hire_quarter,
    dept.department;

CREATE OR REPLACE VIEW v_band_mix AS
SELECT
    dept.department,
    band.band_id,
    band.salary_band,
    COUNT(emp.employee_id) AS employees
FROM dim_department dept
CROSS JOIN dim_band band
LEFT JOIN fact_employee emp
    ON emp.department_id = dept.department_id
   AND emp.band_id = band.band_id
GROUP BY
    dept.department,
    band.band_id,
    band.salary_band;
