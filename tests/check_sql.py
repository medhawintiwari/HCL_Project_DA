"""Check the actual load, view and query files via DuckDB with limited DDL substitutions."""
from pathlib import Path
import duckdb, csv, re
root=Path(__file__).resolve().parents[1]
db=duckdb.connect()
def sql(k):
    return next((root/'sql').glob(k+'*.sql')).read_text(encoding='utf-8')
def read(k):
    with (root/'data'/f'{k}.csv').open(encoding='utf8') as f:
        return list(csv.DictReader(f))

ddl=re.sub(r'VARCHAR2\(\d+ CHAR\)','VARCHAR',sql('01'))
ddl=re.sub(r'NUMBER\(\d+\)','BIGINT',ddl).replace("TRUNC(hire_date,'MM')","date_trunc('month',hire_date)")
db.execute(ddl)
db.execute('BEGIN;\n'+sql('02'))
db.execute(sql('03'))
for stmt in sql('04').split(';'):
    if stmt.strip():
        result=db.execute(stmt).fetchall()
        if 'Should return zero' in stmt:
            assert not result
assert all(r[-1]==0 for r in result)
ranks=db.execute('SELECT employee_id,salary_rank,dense_salary_rank FROM v_employee_ranks ORDER BY employee_id').fetchall()
assert ranks==sorted((p['employee_id'],int(p['salary_rank']),int(p['dense_rank'])) for p in read('employees'))
assert db.execute('SELECT * FROM v_department_pay ORDER BY department').fetchall()==[
    (d['department'],int(d['employees']),int(d['payroll']),float(d['avg_inr']),int(d['median_inr'])) for d in read('departments')]
assert db.execute('SELECT month_start,sum(hires) FROM v_hiring GROUP BY month_start ORDER BY month_start').fetchall()==[
    (__import__('datetime').date.fromisoformat(r['month']+'-01'),int(r['hires'])) for r in read('hiring')]
assert db.execute('SELECT SUM(employees) FROM v_band_mix').fetchone()[0]==1258
print('PASS | Load, four views, seven queries, every salary rank, department KPI and month (DuckDB)')
