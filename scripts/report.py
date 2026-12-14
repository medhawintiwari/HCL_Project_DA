"""Render the sample's four-page project report with ReportLab and Windows Segoe UI."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
from build import read
from clean import ROOT
for key,filename in [('r','segoeui'),('b','segoeuib'),('s','seguisb')]:
    pdfmetrics.registerFont(TTFont(key,'C:/Windows/Fonts/'+filename+'.ttf'))
out=ROOT/'output/pdf'
out.mkdir(parents=True,exist_ok=True)
c=Canvas(str(out/'HCL-Project-report.pdf'),pagesize=(600,840))
c.setTitle('HCL Project | Salary and hiring trends by department')
c.setAuthor('HCL Project')
ink='#142039'
grey='#53617A'
blue='#345EF2'
teal='#087F71'
light='#F2F5FB'
white='#FFFFFF'
rule='#DFE6EF'
def box(x,y,w,h,col=light,r=0):
    c.setFillColor(HexColor(col))
    c.roundRect(x,840-y-h,w,h,r,fill=1,stroke=0)
def line(x,y,a,b,col=rule,width=.7):
    c.setLineWidth(width)
    c.setStrokeColor(HexColor(col))
    c.line(x,840-y,a,840-b)
def txt(x,y,value,size=11,font='r',color=ink,align='left'):
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    {'right':c.drawRightString,'center':c.drawCentredString,'left':c.drawString}[align](x,840-y,str(value))
def paragraph(x,y,s,width=520,size=11,step=16,color=grey):
    for row in simpleSplit(s,'r',size,width):
        txt(x,y,row,size,'r',color)
        y+=step
    return y
def page(i,section,title):
    box(0,0,600,53,ink)
    for k,h in enumerate((8,13,19)):
        box(40+k*7,35-h,5,h,('#4E77FA','#56CAFF','#68E4C6')[k],1)
    txt(69,34,'HCL Project',17,'b',white)
    txt(560,32,section.upper(),9,'b','#6CE3CB','right')
    txt(40,101,title,25,'b')
    line(40,792,560,792)
    txt(40,812,'Synthetic HR data    /    31 December 2025    /    INR',9,'s',grey)
    txt(560,812,f'0{i}    /    04',9,'b',blue,'right')
def heading(y,title):
    txt(40,y,title,15,'b')
def block(x,y,w,title,rows,col=blue):
    box(x,y,w,36+15*len(rows),light,7)
    box(x,y,w,25,col,6)
    txt(x+10,y+17,title,10,'b',white)
    for i,r in enumerate(rows):txt(x+10,y+41+i*15,r,9.3,'s')
dept=sorted(read('departments'),key=lambda x:-float(x['avg_inr']))
page(1,'Findings','Salary and hiring by department')
paragraph(40,130,'An education company wants to know which teams account for the most payroll, when hiring peaks and how equal salaries affect employee rankings. This study uses a fictional roster covering three years of hires.')
box(40,184,520,75,ink,9)
for i,(a,b) in enumerate([('1,258','Employees'),('₹10.12L','Mean salary'),('₹9.10L','Median salary'),('₹127.35Cr','Annual payroll')]):
    x=57+i*129
    txt(x,218,a,19,'b',white)
    txt(x,239,b,10,'s','#BFE1F2')
heading(294,'Engineering has the highest average salary')
for i,d in enumerate(dept):
    y=320+i*23
    txt(40,y,d['department'],10,'s')
    box(153,y-9,310,9,light,4)
    box(153,y-9,310*float(d['avg_inr'])/float(dept[0]['avg_inr']),9,blue,4)
    txt(560,y,'₹%.2fL'%(float(d['avg_inr'])/1e5),11,'b',ink,'right')
paragraph(40,465,'Engineering accounts for 24.1% of employees and 33.8% of payroll. Academics has the largest team with 342 employees. A budget review should separate headcount from pay per person.')
heading(533,'Hiring peaked in July for three consecutive years')
hires=[int(x['hires']) for x in read('hiring')]
for i,n in enumerate(hires):
    x=40+i*14.5
    height=n*1.24
    box(x,657-height,10,height,teal if i%12==6 else '#9FB8FD',2)
    if i%12==6:txt(x+5,650-height,n,10,'b',teal,'center')
for i,t in enumerate(['2023   /   328 hires','2024   /   411 hires','2025   /   519 hires']):
    txt(40+i*174,677,t,10,'s')
paragraph(40,706,'The 2025 cohort was 26.3% larger than the 2024 cohort. For this scenario, reserve onboarding capacity ahead of July. Confirm the pattern against a complete hiring log before acting.')
txt(40,771,'L = lakh (100,000 rupees)      Cr = crore (10,000,000 rupees)',9,'s',grey)
c.showPage()
page(2,'Method','What each metric measures')
paragraph(40,130,'The snapshot contains one row per employee. All salaries are annual amounts in Indian rupees. Hire dates identify the cohorts represented in the snapshot.')
definitions=[
('Employees and hires','Count unique retained IDs. Group each employee once by hire month. A year filter selects people who joined that year.'),
('Mean and median','Divide salary total by employee count for the mean. For the median, sort salaries and take the middle value or the mean of the two middle values.'),
('Annual payroll','Sum current annual salaries in the selection. This is an annualized estimate. It excludes bonuses, benefits and adjustments for months worked.'),
('Salary bands','Use lower-inclusive, upper-exclusive bands in lakhs. The cutoffs are 6, 9, 12 and 15. A salary of exactly ₹9 lakh belongs in the 9 to under 12 band.'),
('Department ranks','Sort salaries from highest to lowest within each department. Both ranks use the complete department, even under a hire-year or band filter.')]
for i,(title,s) in enumerate(definitions):
    y=180+i*53
    line(40,y-12,560,y-12)
    txt(40,y+4,title,10.4,'b',blue)
    paragraph(176,y+4,s,384,10,13)
heading(467,'Oracle star schema')
paragraph(40,488,'Each dimension row can match many employee facts. PK and FK denote primary and foreign keys.',size=10)
for x,y,a,b in [(190,556,225,556),(190,695,225,695),(375,609,410,609)]:
    line(x,y,a,b,blue,1.4)
    txt(x+6,y-4,'1' if x<200 else 'N',8,'b',blue)
    txt(a-10,y-4,'N' if x<200 else '1',8,'b',blue)
block(40,513,150,'dim_department',['PK   department_id','department'],teal)
block(40,627,150,'dim_month',['PK   month_start','hire_year','hire_quarter','month_no'],teal)
block(225,513,150,'fact_employee',['PK   employee_id','employee_name','job_title','FK   department_id','FK   band_id','FK   month_start','hire_date','annual_inr'],ink)
# Connect the month key to the lower edge of the fact table.
line(225,695,236,695,blue,1.4)
line(236,695,236,669,blue,1.4)
block(410,555,150,'dim_band',['PK   band_id','salary_band','lower_inr','upper_inr'],teal)
paragraph(40,755,'Power BI imports the same clean roster as a single table. Python supplies both salary ranks and the band assignment. Oracle derives the ranks independently.',size=10,step=13)
c.showPage()
page(3,'Validation','Data quality and salary checks')
paragraph(40,130,'Python processed 1,271 source rows. It retained 1,258 unique employees and wrote 13 excluded records to data/exceptions.csv with their original CSV line numbers.')
for i,(a,b) in enumerate([
('8 duplicate IDs','Keep the most recent valid update for each ID. If update dates match, the later source line wins. Three superseded rows had different salaries.'),
('5 future hires','Drop records with hire dates after 31 December 2025. Keep hires on the cutoff date.'),
('Formatting','Trim and standardize 48 department labels. Parse 41 salary entries with an INR prefix and thousands separators. These corrections retain employees.'),
('307 tie groups','Keep all 1,019 employees whose salary matches a colleague in their department. Employee IDs distinguish people who earn the same amount.')]):
    y=181+i*51
    txt(40,y,a,11,'b',teal)
    paragraph(171,y,b,389,10,14)
heading(397,'Manual reconciliation by department')
paragraph(40,420,'For each team, divide total annual salary by its employee count. Compare the result with the average returned by the SQL view, rounded to the nearest paisa.',size=10,step=14)
box(40,451,520,25,ink,4)
for j,(x,t) in enumerate(zip([49,253,315,438,550],['Department','Total INR','People','Manual mean','SQL mean'])):
    txt(x,468,t,9.3,'b',white,'right' if j else 'left')
for i,d in enumerate(sorted(dept,key=lambda r:r['department'])):
    y=494+i*25
    mean=int(d['payroll'])/int(d['employees'])
    if i%2==0:box(40,y-16,520,24,light)
    for j,(x,t) in enumerate(zip([49,253,315,438,550],[d['department'],f"{int(d['payroll']):,}",d['employees'],f'{mean:,.2f}',f"{float(d['avg_inr']):,.2f}"])):
        txt(x,y,t,10,'s',ink,'right' if j else 'left')
heading(666,'A tie at the top of Academics')
paragraph(40,690,'E0980 and E0992 both earn ₹1,790,000 and share first place. E1084 earns ₹1,750,000. Two people earn more, so RANK gives 3. There is only one higher salary level, so DENSE_RANK gives 2.',size=10.5,step=15)
paragraph(40,746,'All 1,258 rank pairs and all 36 monthly totals matched the independent checks. The SQL test used DuckDB with adapted table definitions. Oracle execution is still unverified.',size=10,step=14)
c.showPage()
page(4,'Walkthrough','Explore the dashboard')
paragraph(40,129,'Open Dashboard.html in a browser. The page includes the sample data and runs offline. The charts, employee directory and CSV export respond to your selection.')
c.drawImage(str(ROOT/'docs/overview.png'),40,228,width=520,height=442,preserveAspectRatio=True)
line(40,623,560,623)
for i,(title,s) in enumerate([
('01    Hiring trend','Choose 2025 and select July. The report narrows to the 68 employees who joined that month. Use Reset to return to the full roster.'),
('02    Salary bands','Select ₹6-9L. The band includes 440 people, or 35.0% of the sample. Select the band again to clear the filter.'),
('03    Salary ranks','Open Academics, then select View all 342 employees. Compare the first three rows and export the filtered directory as CSV.')]):
    y=649+i*46
    txt(40,y,title,10,'b',blue)
    paragraph(168,y,s,392,10,14)
c.showPage()
c.save()
