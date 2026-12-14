"""Bundle a standalone offline dashboard from the audited CSVs."""
from clean import ROOT, DATA, BANDS,run
import base64
import csv
import json

def read(key):
    with (DATA/f"{key}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))

def build():
    web=ROOT/"web"
    people=read("employees")
    for p in people:
        for key in ["annual_inr","salary_rank","dense_rank","band_id"]:
            p[key]=int(p[key])
    payload=dict(people=people,months=[r["month"] for r in read("hiring")],
                 audit=read("exceptions"),bands=BANDS)
    html=(web/"template.html").read_text(encoding="utf-8")
    html=html.replace("__FONT__",base64.b64encode((web/"Inter.woff2").read_bytes()).decode())
    html=html.replace("__STYLE__",(web/"style.css").read_text(encoding="utf-8"))
    html=html.replace("__JS__",(web/"app.js").read_text(encoding="utf-8"))
    html=html.replace("__DATA__",json.dumps(payload,ensure_ascii=False).replace("<",r"\u003c"))
    (ROOT/"Dashboard.html").write_text(html,encoding="utf-8")
if __name__=="__main__":
    run()
    build()
