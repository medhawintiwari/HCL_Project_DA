"""Generate a deterministic fictional roster. Run only to replace the demo input."""
import csv
import random
from calendar import monthrange
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
TEAMS = [
    ("Engineering", 24, 144, "Software Engineer", "Data Engineer"),
    ("Academics", 26, 92, "Instructor", "Curriculum Designer"),
    ("Sales", 17, 83, "Admissions Advisor", "Account Executive"),
    ("Operations", 15, 76, "Program Coordinator", "Student Advisor"),
    ("Marketing", 10, 104, "Growth Analyst", "Content Strategist"),
    ("Human Resources", 8, 96, "HR Partner", "Recruiter"),
]
# Counts are intentionally seasonal, with the largest intake before the academic term.
COUNTS = [19,23,18,27,33,30,44,37,26,28,25,18,
          25,30,25,34,40,36,54,44,33,37,29,24,
          34,39,31,43,52,46,68,57,40,48,36,25]
FIRST = "Aditi Dev Aanya Rishi Nisha Aman Neha Kabir Varun Fatima Isha Rhea Saira Rohan Nikhil Tanya Meera Tara Sara Arjun Vani Madhav Anil Riya Preeti Aditya Ajay Shreya Anjali Karan Shivani Jai Sahil Dhruv Diya Saanvi Vihaan Ved Arya Myra Arnav Aarav Noor Alia Atharv Priya Naina Farah Pooja Ashish".split()
LAST = "Mehta Kapoor Sethi Jain Sharma Reddy Das Menon Iyer Nair Rao Khan Patel Singh Bansal Gupta Malhotra Shah Roy Joshi Thakur Kulkarni Agarwal Verma Kumar Mishra Chandra Desai Ali Pillai Sen Bose Paul Ghosh Bhat Anand Bedi Saxena Dutta Yadav Nanda Naidu Thomas Kapoor Gill Pandey Prasad Kaur".split()

def generate():
    rng = random.Random(304)
    names = sorted({f"{a} {b}" for a in FIRST for b in LAST})
    rng.shuffle(names)
    rows = []
    for m, count in enumerate(COUNTS):
        year, month = 2023+m//12, m%12+1
        for _ in range(count):
            i = len(rows)+1
            d, _, base, a, b = rng.choices(TEAMS, weights=[t[1] for t in TEAMS])[0]
            hired = date(year,month,rng.randint(1,monthrange(year,month)[1]))
            tier = rng.choices([0,1,2,3],weights=[18,49,25,8])[0]
            title = ["Junior ","","Senior ","Lead "][tier]+rng.choice([a,b])
            salary = round(base*[.59,.88,1.26,1.68][tier]*rng.uniform(.82,1.18))*10000
            rows.append([f"E{i:04}",names.pop(),d,title,str(hired),str(salary),"2025-12-01"])
    rng.shuffle(rows)
    for j,row in enumerate(rows):
        if j%27==0:
            row[2]=" "+row[2].upper()+" "
        if j%31==0:
            row[5]=f"INR {int(row[5]):,}"
    for j in range(8):
        r=rows[j].copy()
        if j<3:
            r[5]=str(600000+j*50000)
        r[6]="2025-11-01"
        rows.append(r)
    for j in range(5):
        rows.append([f"F{j+1:04}",names.pop(),"Sales","Admissions Advisor",
                     str(date(2026,1,12)+timedelta(days=13*j)),"620000","2025-12-01"])
    rng.shuffle(rows)
    with (ROOT/"data/hr_raw.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow("employee_id employee_name department job_title hire_date annual_inr updated_on".split())
        writer.writerows(rows)
if __name__=="__main__":
    generate()
