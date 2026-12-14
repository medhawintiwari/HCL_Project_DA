"""Generate the local Power BI Desktop project. No absolute data paths."""
import base64
import json
from hashlib import sha1
import zlib
from build import read
from clean import ROOT

ROOT_BI=ROOT/"powerbi"
R=ROOT_BI/"HCL-Project.Report"
M=ROOT_BI/"HCL-Project.SemanticModel"
D=R/"definition"
BASE="https://developer.microsoft.com/json-schemas/fabric/"
def write(path,schema="",**obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    if schema:
        obj={"$schema":BASE+schema+"/schema.json",**obj}
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf8")

def model():
    rows=read("employees")
    cols=[("ID","employee_id"),("Employee","employee_name"),("Department","department"),
          ("Role","job_title"),("Hire date","hire_date"),("Salary INR","annual_inr"),
          ("Band number","band_id"),("Salary band","salary_band"),("Salary rank","salary_rank"),
          ("Dense rank","dense_rank"),("Hire year","year"),("Hire quarter","quarter"),("Month","month")]
    for r in rows:
        d=r["hire_date"]
        r.update(year=d[:4],quarter=d[:4]+" Q"+str((int(d[5:7])+2)//3),month=d[:7])
    # JSON arrays are compressed with raw DEFLATE for Power Query's built-in Binary.Decompress.
    payload=json.dumps([[r[k] for _,k in cols] for r in rows],separators=(",",":")).encode()
    encoded=base64.b64encode(zlib.compress(payload,9)[2:-4]).decode()
    types={"Salary INR":"int64","Band number":"int64","Salary rank":"int64","Dense rank":"int64","Hire date":"dateTime"}
    columns=[]
    expressions=[]
    for name,_ in cols:
        dtype=types.get(name,"string")
        col=dict(name=name,dataType=dtype,sourceColumn=name,summarizeBy="none")
        if name=="Band number":col["isHidden"]=True
        if name=="Salary band":col["sortByColumn"]="Band number"
        if name=="Hire date":col["formatString"]="dd MMM yyyy"
        if name=="Salary INR":col["formatString"]='"₹"#,0'
        columns.append(col)
        mtype={"int64":"Int64.Type","dateTime":"type date","string":"type text"}[dtype]
        expressions.append('{"'+name+'", '+mtype+'}')
    mquery=["let",f'    Raw = Json.Document(Binary.Decompress(Binary.FromText("{encoded}", BinaryEncoding.Base64), Compression.Deflate)),',
            '    Rows = Table.FromRows(Raw, {'+', '.join(json.dumps(c[0]) for c in cols)+'}),',
            '    Typed = Table.TransformColumnTypes(Rows, {'+', '.join(expressions)+'}, "en-US")','in','    Typed']
    measures=[
        ("Employees","COUNTROWS('Roster')","#,0"),
        ("Average salary","DIVIDE(AVERAGE('Roster'[Salary INR]),100000)",'"₹"0.00"L"'),
        ("Median salary","DIVIDE(MEDIAN('Roster'[Salary INR]),100000)",'"₹"0.00"L"'),
        ("Annual payroll","DIVIDE(SUM('Roster'[Salary INR]),10000000)",'"₹"0.00"Cr"'),
        ("Mean INR","AVERAGE('Roster'[Salary INR])",'"₹"#,0.00'),
        ("Payroll INR","SUM('Roster'[Salary INR])",'"₹"#,0')]
    roster=dict(name="Roster",columns=columns,
        partitions=[dict(name="Roster",mode="import",source=dict(type="m",expression=mquery))],
        measures=[dict(name=n,expression=e,formatString=f) for n,e,f in measures])
    write(M/"model.bim",name="HCL Project",compatibilityLevel=1567,model=dict(
          culture="en-US",sourceQueryCulture="en-US",defaultPowerBIDataSourceVersion="powerBI_V3",
          tables=[roster],annotations=[dict(name="PBI_QueryOrder",value='["Roster"]')]))
    return {n for n,_,_ in measures}

def expr(s):
    val=("'"+s.replace("'","''")+"'") if isinstance(s,str) else (str(s).lower() if isinstance(s,bool) else str(s)+"D")
    return {"expr":{"Literal":{"Value":val}}}
def color(s):
    return {"solid":{"color":expr(s)}}
def fmt(**props):
    return [{"properties":props}]
def uid(s):
    return sha1(s.encode()).hexdigest()[:20]

def build():
    measures=model()
    write(ROOT_BI/"HCL-Project.pbip","pbip/pbipProperties/1.0.0",version="1.0",
          artifacts=[dict(report=dict(path="HCL-Project.Report"))],settings=dict(enableAutoRecovery=True))
    write(M/"definition.pbism","item/semanticModel/definitionProperties/1.0.0",version="1.0",settings={})
    write(R/"definition.pbir","item/report/definitionProperties/2.0.0",version="4.0",datasetReference=dict(byPath=dict(path="../HCL-Project.SemanticModel")))
    schema="item/report/definition/"
    write(D/"version.json",schema+"versionMetadata/1.0.0",version="2.0.0")
    write(R/"StaticResources/RegisteredResources/HCL-Project.json",name="HCL Project",
          dataColors=["#365FF4","#09AF9B","#8959E9","#F09831","#F06781","#289FD5"],
          foreground="#142039",background="#FFFFFF",tableAccent="#365FF4")
    write(D/"report.json",schema+"report/2.1.0",
          themeCollection=dict(customTheme=dict(name="HCL-Project.json",reportVersionAtImport="5.59",type="RegisteredResources")),
          resourcePackages=[dict(name="RegisteredResources",type="RegisteredResources",
            items=[dict(name="HCL-Project.json",path="HCL-Project.json",type="CustomTheme")])])
    names=["Salary and hiring","Salary ranks","Hiring detail"]
    write(D/"pages/pages.json",schema+"pagesMetadata/1.0.0",pageOrder=list(map(uid,names)),activePageName=uid(names[0]))
    def field(k):
        return {"Measure" if k in measures else "Column":dict(Expression=dict(SourceRef=dict(Entity="Roster")),Property=k)}
    for index,title in enumerate(names):
        page=D/"pages"/uid(title)
        write(page/"page.json",schema+"page/2.0.0",name=uid(title),displayName=title,
              displayOption="FitToPage",width=1280,height=760,objects=dict(
              background=fmt(color=color("#F2F5FB"),transparency=expr(0))))
        order=0
        def visual(kind,label,rect,roles=None,sort=None,objects=None):
            nonlocal order
            order+=1
            name=uid(title+str(order))
            x,y,w,h=rect
            query={}
            for role,keys in (roles or {}).items():
                projections=[]
                for i,k in enumerate(keys):
                    proj=dict(field=field(k),queryRef="Roster."+k,nativeQueryRef=k)
                    if role=="Category":proj.update(active=i==0)
                    projections.append(proj)
                query[role]=dict(projections=projections)
            config=dict(visualType=kind,visualContainerObjects=dict(
                background=fmt(show=expr(True),color=color("#FFFFFF"),transparency=expr(0)),
                border=fmt(show=expr(True),color=color("#E0E6F0"),radius=expr(12)),
                title=fmt(show=expr(bool(label)),text=expr(label),fontColor=color("#142039"),fontSize=expr(13))))
            if query:config.update(query=dict(queryState=query))
            if sort:
                k,direction=sort
                config["query"]["sortDefinition"]=dict(sort=[dict(field=field(k),direction=direction)])
            if objects:config["objects"]=objects
            write(page/"visuals"/name/"visual.json",schema+"visualContainer/2.1.0",
                name=name,position=dict(x=x,y=y,z=order*1000,width=w,height=h,tabOrder=order*1000),visual=config)
        def textblock(text,rect):
            visual("textbox","",rect,objects={"general":fmt(paragraphs=[dict(textRuns=[
                dict(value=text,textStyle=dict(fontSize="18pt",fontWeight="bold",color="#142039"))])])})
        textblock("HCL Project   /   "+title,(20,16,485,68))
        for j,attr in enumerate(["Department","Hire year","Salary band"]):
            visual("slicer","",(520+250*j,16,240,68),{"Values":[attr]},
                objects=dict(data=fmt(mode=expr("Dropdown")),header=fmt(show=expr(True))))
        if index==0:
            for j,k in enumerate(["Employees","Average salary","Median salary","Annual payroll"]):
                visual("card",k,(20+j*313,98,301,115),{"Values":[k]},objects=dict(
                    labels=fmt(color=color(["#365FF4","#078D7B","#8553D3","#C8750F"][j]),fontSize=expr(25),labelDisplayUnits=expr(1)),
                    categoryLabels=fmt(show=expr(False))))
            visual("lineChart","Monthly hires",(20,227,739,248),{"Category":["Month"],"Y":["Employees"]},("Month","Ascending"))
            visual("donutChart","Salary bands",(773,227,487,248),{"Category":["Salary band"],"Y":["Employees"]})
            visual("clusteredBarChart","Average annual salary by department",(20,489,610,251),
                    {"Category":["Department"],"Y":["Mean INR"]},("Mean INR","Descending"))
            visual("tableEx","Department totals",(644,489,616,251),
                    {"Values":["Department","Employees","Average salary","Median salary","Annual payroll"]},("Average salary","Descending"))
        elif index==1:
            visual("tableEx","Department ranks   ·   Ties share a position. Dense rank skips no positions.",(20,100,1240,640),
                {"Values":["Department","Salary rank","Dense rank","ID","Employee","Role","Hire date","Salary INR","Salary band"]},
                ("Department","Ascending"))
        else:
            visual("clusteredColumnChart","Hires   ·   Drill from year to quarter to month",(20,100,1240,310),
                {"Category":["Hire year","Hire quarter","Month"],"Y":["Employees"]},("Hire year","Ascending"))
            visual("lineChart","Monthly hiring by department",(20,424,1240,316),
                {"Category":["Month"],"Series":["Department"],"Y":["Employees"]},("Month","Ascending"))
if __name__=="__main__":
    build()
