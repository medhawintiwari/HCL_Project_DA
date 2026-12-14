SELECT * FROM v_department_pay ORDER BY avg_inr DESC;

-- Three highest pay levels per team, including every tie.
SELECT department, employee_id, employee_name, annual_inr, salary_rank, dense_salary_rank
FROM v_employee_ranks
WHERE dense_salary_rank <= 3
ORDER BY department, annual_inr DESC, employee_id;

SELECT month_start, SUM(hires) AS hires
FROM v_hiring GROUP BY month_start ORDER BY month_start;

SELECT department, hire_year, SUM(hires) AS hires
FROM v_hiring GROUP BY department, hire_year ORDER BY department, hire_year;

SELECT department, salary_band, employees,
       ROUND(100 * employees / NULLIF(SUM(employees) OVER (PARTITION BY department),0),1) AS pct
FROM v_band_mix ORDER BY department, band_id;

-- Should return zero rows.
SELECT f.employee_id FROM fact_employee f JOIN dim_band b ON f.band_id=b.band_id
WHERE f.annual_inr < b.lower_inr OR f.annual_inr >= b.upper_inr;

-- Independent check of each average.
SELECT department, payroll, employees, ROUND(payroll / NULLIF(employees,0),2) AS manual_avg,
       avg_inr, ROUND(payroll / NULLIF(employees,0),2) - avg_inr AS difference
FROM v_department_pay ORDER BY department;
