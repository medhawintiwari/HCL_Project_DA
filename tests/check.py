"""Independent acceptance checks for the delivered sample. No dependencies."""
from pathlib import Path
import csv,sys
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from datetime import date

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from clean import clean

def read(name):
    with (root/'data'/f'{name}.csv').open(encoding='utf8') as f:
        return list(csv.DictReader(f))
raw,people,excluded,summary,hiring=map(read,['hr_raw','employees','exceptions','departments','hiring'])
assert len(raw)==1271 and len(people)==len({p['employee_id'] for p in people})==1258
assert len(raw)==len(people)+len(excluded)
assert Counter(r['reason'] for r in excluded)=={'Duplicate ID':8,'Future hire':5}
by_id={r['employee_id']:r for r in sorted(raw,key=lambda r:r['updated_on'])}
assert {k for k,r in by_id.items() if r['hire_date']<='2025-12-31'}=={r['employee_id'] for r in people}
for p in people:
    original=by_id[p['employee_id']]
    pay=int(p['annual_inr'])
    assert pay==int(''.join(c for c in original['annual_inr'] if c.isdigit()))
    assert p['department']==original['department'].strip().title()
    assert p['hire_date']==original['hire_date']<='2025-12-31'
    assert int(p['band_id'])==min(5,max(1,pay//300000))
assert sum(int(p['annual_inr']) for p in people)==1273540000
for dept in summary:
    team=[p for p in people if p['department']==dept['department']]
    values=[int(p['annual_inr']) for p in team]
    n=len(team)
    amount=sum(values)
    mean=(Decimal(amount)/n).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    assert Decimal(dept['avg_inr'])==mean and int(dept['payroll'])==amount and int(dept['employees'])==n
    assert int(dept['median_inr'])==(sorted(values)[n//2]+sorted(values)[(n-1)//2])/2
    for p in team:
        higher=[s for s in values if s>int(p['annual_inr'])]
        assert int(p['salary_rank'])==len(higher)+1
        assert int(p['dense_rank'])==len(set(higher))+1
    print(dept['department'],amount,'/',n,'=',mean)
assert len(summary)==6
actual=Counter(r['hire_date'][:7] for r in people)
assert len(hiring)==36 and actual=={r['month']:int(r['hires']) for r in hiring}
assert actual.most_common(1)==[('2025-07',68)]
print('Hiring totals',Counter(p['hire_date'][:4] for p in people))
ties=Counter((p['department'],p['annual_inr']) for p in people)
print('Tie groups and employees',sum(t>1 for t in ties.values()),sum(t for t in ties.values() if t>1))
test=[dict(raw[0],annual_inr=str(s),employee_id=str(i),hire_date='2025-12-31')
      for i,s in enumerate([599999,600000,900000,1200000,1500000,0])]
valid,rejected,_=clean(test)
assert [r['band_id'] for r in valid]==[5,4,3,2,1] and rejected[0]['reason']=='Invalid record'
print('PASS | Full roster, department calculations, monthly hiring, boundaries and ranks')
