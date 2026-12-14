"""Create portable insert statements, without Oracle server-side file paths."""
from clean import ROOT, TEAMS
from build import read
def quote(s):
    return "'"+s.replace("'","''")+"'"

def generate():
    out=["-- Generated from data/employees.csv. Run in an empty schema after 01_tables.sql."]
    for i,t in enumerate(TEAMS,1):
        out.append(f"INSERT INTO dim_department VALUES ({i},{quote(t)});")
    edges=[0,600000,900000,1200000,1500000,'NULL']
    for i,b in enumerate(['Under 6L','6L to <9L','9L to <12L','12L to <15L','15L and above'],1):
        out.append(f"INSERT INTO dim_band VALUES ({i},'{b}',{edges[i-1]},{edges[i]});")
    for m in read('hiring'):
        k=m["month"]
        year,month=map(int,k.split('-'))
        out.append(f"INSERT INTO dim_month VALUES (DATE '{k}-01',{year},{(month+2)//3},{month});")
    for p in read('employees'):
        fields=[quote(p[k]) for k in ['employee_id','employee_name','job_title']]
        h=p['hire_date']
        fields.extend([str(1+TEAMS.index(p['department'])),p['band_id'],f"DATE '{h[:7]}-01'",f"DATE '{h}'",str(int(p['annual_inr']))])
        out.append("INSERT INTO fact_employee VALUES ("+",".join(fields)+");")
    (ROOT/'sql/02_load.sql').write_text('\n'.join(out+['COMMIT;','']),encoding='utf-8')
if __name__=='__main__':
    generate()
