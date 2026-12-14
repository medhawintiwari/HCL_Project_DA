-- A tie is defined by salary alone. Use employee_id only in the final presentation order.
CREATE OR REPLACE VIEW v_employee_ranks AS
SELECT f.employee_id, f.employee_name, d.department, f.job_title,
       f.hire_date, f.month_start, b.salary_band, f.annual_inr,
       RANK() OVER (PARTITION BY f.department_id ORDER BY f.annual_inr DESC) AS salary_rank,
       DENSE_RANK() OVER (PARTITION BY f.department_id ORDER BY f.annual_inr DESC) AS dense_salary_rank
FROM fact_employee f
JOIN dim_department d ON d.department_id = f.department_id
JOIN dim_band b ON b.band_id = f.band_id;

CREATE OR REPLACE VIEW v_department_pay AS
SELECT d.department, COUNT(f.employee_id) AS employees,
       SUM(f.annual_inr) AS payroll, ROUND(AVG(f.annual_inr),2) AS avg_inr,
       MEDIAN(f.annual_inr) AS median_inr
FROM dim_department d LEFT JOIN fact_employee f ON f.department_id = d.department_id
GROUP BY d.department;

CREATE OR REPLACE VIEW v_hiring AS
SELECT m.month_start, m.hire_year, m.hire_quarter, d.department,
       COUNT(f.employee_id) AS hires
FROM dim_month m CROSS JOIN dim_department d
LEFT JOIN fact_employee f ON f.month_start = m.month_start AND f.department_id = d.department_id
GROUP BY m.month_start, m.hire_year, m.hire_quarter, d.department;

CREATE OR REPLACE VIEW v_band_mix AS
SELECT d.department, b.band_id, b.salary_band, COUNT(f.employee_id) AS employees
FROM dim_department d CROSS JOIN dim_band b
LEFT JOIN fact_employee f ON f.department_id = d.department_id AND f.band_id = b.band_id
GROUP BY d.department, b.band_id, b.salary_band;
