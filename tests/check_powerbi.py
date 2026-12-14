"""Check the embedded Power Query payload and report bindings without starting Desktop."""
from pathlib import Path
import json, csv, zlib, base64, re
root=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

bi=root/'powerbi'
report=bi/read(bi/'HCL-Project.pbip')['artifacts'][0]['report']['path']
model=(report/read(report/'definition.pbir')['datasetReference']['byPath']['path']).resolve()
table=read(model/'model.bim')['model']['tables'][0]
source=table['partitions'][0]['source']['expression']
data=re.search(r'Binary.FromText\("([^"]+)"',source[1]).group(1)
records=json.loads(zlib.decompress(base64.b64decode(data),-15))
with (root/'data/employees.csv').open(encoding='utf-8') as f:
    expected=list(csv.DictReader(f))
assert len(records)==len(expected)==1258
fields={c['name'] for c in table['columns']+table['measures']}
assert len(fields)==len(table['columns'])+len(table['measures'])
for row,p in zip(records,expected):
    d=p['hire_date']
    assert row==[p[k] for k in ['employee_id','employee_name','department','job_title','hire_date','annual_inr',
                                'band_id','salary_band','salary_rank','dense_rank']]+[
                                    d[:4],d[:4]+' Q'+str((int(d[5:7])+2)//3),d[:7]]
pages=report/'definition/pages'
count=0
for key in read(pages/'pages.json')['pageOrder']:
    page=read(pages/key/'page.json')
    assert key==page['name']
    for path in (pages/key/'visuals').glob('*/visual.json'):
        obj=read(path)
        pos=obj['position']
        assert pos['x']+pos['width']<=page['width'] and pos['y']+pos['height']<=page['height']
        for role in obj['visual'].get('query',{}).get('queryState',{}).values():
            for p in role['projections']:
                field=next(iter(p['field'].values()))
                assert field['Expression']['SourceRef']['Entity']==table['name']
                assert field['Property'] in fields
        count+=1
assert count==23
print('PASS | Embedded roster, page order, visual bounds and all 23 visual bindings')
