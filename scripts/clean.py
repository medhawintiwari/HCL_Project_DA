"""Normalize and audit the snapshot, derive ranks and publish consistent CSVs."""
from collections import Counter, defaultdict
import csv
from datetime import date
from pathlib import Path
import re
from statistics import median
ROOT = Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
AS_OF=date(2025,12,31)
BANDS=["Under ₹6L","₹6L – <₹9L","₹9L – <₹12L","₹12L – <₹15L","₹15L and above"]
TEAMS=["Academics","Engineering","Human Resources","Marketing","Operations","Sales"]

def save(name,rows,fields=None):
    with (DATA/f"{name}.csv").open("w",newline="",encoding="utf-8") as f:
        out=csv.DictWriter(f,fieldnames=fields or list(rows[0]))
        out.writeheader()
        out.writerows(rows)

def normalize(r):
    row={k:v.strip() for k,v in r.items()}
    row["employee_id"]=row["employee_id"].upper()
    row["department"]=row["department"].title()
    row["annual_inr"]=int(re.sub(r"^INR\s*","",row["annual_inr"].replace(",",""),flags=re.I))
    for key in ["hire_date","updated_on"]:
        row[key]=date.fromisoformat(row[key]).isoformat()
    if not all(row.values()) or row["annual_inr"]<=0 or row["department"] not in TEAMS:
        raise ValueError
    if date.fromisoformat(row["updated_on"])>AS_OF:
        raise ValueError
    return row

def clean(raw):
    winners={}
    audit=[]
    def reject(line,r,why):
        audit.append(dict(source_line=line,employee_id=r["employee_id"],reason=why,
                          hire_date=r["hire_date"],updated_on=r["updated_on"]))
    for line,r in enumerate(raw,2):
        try:
            row=normalize(r)
        except (ValueError,TypeError,AttributeError):
            reject(line,r,"Invalid record")
            continue
        key=row["employee_id"]
        # Compare ISO dates, then source line if the timestamps tie.
        if key in winners:
            if winners[key][1]["updated_on"]>row["updated_on"]:
                reject(line,row,"Duplicate ID")
                continue
            reject(*winners[key],"Duplicate ID")
        winners[key]=(line,row)
    teams=defaultdict(list)
    for line,row in winners.values():
        if row["hire_date"]>AS_OF.isoformat():
            reject(line,row,"Future hire")
            continue
        row.pop("updated_on")
        pay=row["annual_inr"]
        row["band_id"]=1+sum(pay>=edge for edge in [600000,900000,1200000,1500000])
        row["salary_band"]=BANDS[row["band_id"]-1]
        teams[row["department"]].append(row)
    rows=[]
    summary=[]
    for team,people in sorted(teams.items()):
        people.sort(key=lambda x:(-x["annual_inr"],x["employee_id"]))
        previous=None
        dense=0
        for i,p in enumerate(people,1):
            if p["annual_inr"]!=previous:
                rank=i
                dense+=1
                previous=p["annual_inr"]
            p.update(salary_rank=rank,dense_rank=dense)
        rows.extend(people)
        values=[p["annual_inr"] for p in people]
        summary.append(dict(department=team,employees=len(values),payroll=sum(values),
                            avg_inr=f"{sum(values)/len(values):.2f}",median_inr=int(median(values))))
    return rows,sorted(audit,key=lambda x:x["source_line"]),summary

def run():
    with (DATA/"hr_raw.csv").open(encoding="utf-8-sig") as f:
        raw=list(csv.DictReader(f))
    rows,issues,summary=clean(raw)
    save("employees",rows)
    save("exceptions",issues,["source_line","employee_id","reason","hire_date","updated_on"])
    save("departments",summary)
    counts=Counter(r["hire_date"][:7] for r in rows)
    save("hiring",[dict(month=m,hires=counts[m]) for y in range(int(min(counts)[:4]),AS_OF.year+1)
                   for n in range(1,13) if (m:=f"{y}-{n:02}")<=str(AS_OF)[:7]])
    print(len(raw),"inputs",len(rows),"employees",len(issues),"exceptions",sum(r["annual_inr"] for r in rows),"INR")
if __name__=="__main__":
    run()
