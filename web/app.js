const $=q=>document.querySelector(q);
const icons={
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 ranks:'M3 20v-7h5v7z M10 20V4h5v16z M17 20V9h5v11z',
 check:'M12 2 3.5 5v6Q4 18 12 22q8-4 8.5-11V5z M8 12l3 3 5-6',
 download:'M12 3v12 M7 10l5 5 5-5 M4 15v5h16v-5',
 people:'M16 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M9 3a4 4 0 1 0 .01 8A4 4 0 0 0 9 3 M16 3a4 4 0 0 1 0 8 M18 14q4 1 4 7',
 rupee:'M6 4h13 M6 9h13 M6 4h4a5 5 0 0 1 0 10H7l8 7',
 layers:'m2 7 10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 wallet:'M20 8V6H5a2 2 0 0 1 0-4h12v4 M3 4v15q0 2 2 2h15v-5 M21 11h-5a2.5 2.5 0 0 0 0 5h5z',
 office:'M3 21h18M5 21V3h10v18 M15 9h5v12M8 7h.5M11 7h.5M8 11h.5M11 11h.5M9 21v-5h2v5',
 date:'M3 5h18v16H3z M3 10h18M8 3v4M16 3v4',
 down:'m6 9 6 6 6-6',right:'m9 6 6 6-6 6',close:'m6 6 12 12M6 18 18 6',reset:'M4 11a8 8 0 1 1 2 7M4 4v7h7',
 search:'M10 3a7 7 0 1 0 .01 14A7 7 0 0 0 10 3 M15 15l6 6',
 code:'m7 7-5 5 5 5 M17 7l5 5-5 5M14 4l-4 16',book:'M12 6q-5-3-10-1v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
 chart:'M3 19h18 M4 15l6-6 4 4 7-9 M15 4h6v6',gear:'M12 3 4 7.5v9L12 21l8-4.5v-9z M12 9a3 3 0 1 0 .01 6A3 3 0 0 0 12 9',
 voice:'M3 8h5l12-5v16L8 14H3z M8 8v6l2 7H6l-2-7'
};
const icon=(key,s=18)=>`<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${icons[key]}"/></svg>`;
const color=['#0f766e','#2563eb','#7c3aed','#d97706','#e11d48','#0284c7'];
const teams=[...new Set(people.map(p=>p.department))].sort();
const years=[...new Set(months.map(m=>m.slice(0,4)))].reverse();
const money=v=>'₹'+(v/100000).toFixed(2)+'L',pay=v=>v>=1e7?'₹'+(v/1e7).toFixed(2)+'Cr':money(v);
const num=v=>v.toLocaleString('en-IN'),full=v=>'₹'+num(Math.round(v));
const fmt=m=>new Date(m+'-01T00:00:00').toLocaleDateString('en-GB',{month:'short',year:'numeric'});
const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const group=(arr,key)=>{let g=new Map();for(let r of arr){let k=key(r);if(!g.has(k))g.set(k,[]);g.get(k).push(r)}return g};
const period=(m,q)=>q?m.slice(0,4)+' Q'+Math.ceil(+m.slice(5,7)/3):m.slice(0,7);
function stats(rows){
 let a=rows.map(r=>r.annual_inr).sort((a,b)=>a-b),n=a.length,total=a.reduce((s,x)=>s+x,0);
 return [n,n?total/n:0,n?(a[n>>1]+a[(n-1)>>1])/2:0,total]
}
const pages=['Overview','Salary ranks','Data quality'];
const state={view:0,quarter:false,dept:'',year:'',band:'',date:'',search:'',page:0,sort:'department',dir:1};
function filtered(skip=''){
 let s=state;
 return people.filter(p=>(!s.dept||p.department===s.dept)&&(!s.year||p.hire_date.startsWith(s.year))&&
 (skip==='band'||!s.band||p.salary_band===s.band)&&(skip==='date'||!s.date||period(p.hire_date,s.date.includes('Q'))===s.date));
}
function change(patch){
 Object.assign(state,{page:0},patch);
 if($('#drawer').open)$('#drawer').close();
 render();
}
const select=(key,label,options,ic)=>`<label class="field">${icon(ic,17)}<select aria-label="${label}" id="${key}"><option value="">${label}</option>${options.map(v=>`<option ${v===state[key]?'selected':''}>${esc(v)}</option>`).join('')}</select>${icon('down',15)}</label>`;
function render(){
 hide();
 let s=state;
 $('nav').innerHTML=pages.map((p,i)=>`<button data-page="${i}" class="${s.view===i?'current':''}" ${s.view===i?'aria-current="page"':''}>${icon(['grid','ranks','check'][i],17)}${p}</button>`).join('');
 $('#export').innerHTML=icon('download',16)+'Export CSV';
 $('h1').textContent=['Salary & hiring overview','Salary ranks','Data quality'][s.view];
 $('#subtitle').textContent=s.view===2?'Full source file · Snapshot as of 31 Dec 2025':'Annual salaries in INR  ·  Snapshot as of 31 Dec 2025';
 $('#filters').innerHTML=s.view===2?'':select('dept','All departments',teams,'office')+select('year','All hire years',years,'date')+(s.view===1?select('band','All salary bands',bands,'layers'):'')+`<button title="Reset filters" aria-label="Reset filters" class="square" id="reset">${icon('reset')}</button>`;
 let tags=['date','band'].filter(k=>s[k]).map(k=>`<button class="pill" data-clear="${k}">${k==='date'&&!s.date.includes('Q')?fmt(s[k]):esc(s[k])}${icon('close',14)}</button>`).join('');
 $('#active').innerHTML=tags&&s.view!==2?`<div class="tags">${tags}</div>`:'';
 if(s.view===0)overview();
 else if(s.view===1)ranks();
 else quality();
}
function spark(values,c,i){
 let max=Math.max(...values),min=Math.min(...values);
 let points=values.map((v,j)=>[j*100/(values.length-1||1),39-31*(v-min)/(max-min||1)]);
 let d='M'+points[0].join(' ');
 for(let j=1;j<points.length;j++){
  let [x,y]=points[j],[a,b]=points[j-1],h=(a+x)/2;
  d+=` C${h} ${b},${h} ${y},${x} ${y}`
 }
 return `<svg class="spark" viewBox="0 0 100 50" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="sp${i}" x2="0" y2="1"><stop stop-color="${c}" stop-opacity=".2"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></linearGradient></defs><path d="${d} L100 50H0Z" fill="url(#sp${i})"/><path d="${d}" fill="none" stroke="${c}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
}
function overview(){
 let rows=filtered(),k=stats(rows),vals=[num(k[0]),money(k[1]),money(k[2]),pay(k[3])];
 let bymonth=group(rows,r=>r.hire_date.slice(0,7));
 let series=months.filter(m=>bymonth.has(m)).slice(-12).map(m=>stats(bymonth.get(m)));
 let tiles=['Employees','Average salary','Median salary','Annual payroll'].map((label,i)=>`<div class="tile" title="${i?full(k[i]):num(k[0])} · Trend by hire month, last ${series.length} non-empty months"><div class="tile-head"><i style="color:${color[i]};background:${color[i]}17">${icon(['people','rupee','layers','wallet'][i],19)}</i>${label}</div><div class="value">${k[0]?vals[i]:'—'}</div>${series.length>1?spark(series.map(a=>a[i]),color[i],i):''}</div>`).join('');
 let depts=[...group(rows,r=>r.department)].map(([d,r])=>[d,...stats(r)]).sort((a,b)=>b[2]-a[2]);
 let table=depts.map(([d,n,avg,med,total])=>{
  let i=teams.indexOf(d);
  return `<tr data-drill="${esc(d)}"><td><button class="title" aria-label="Explore ${esc(d)}"><i style="color:${color[i]};background:${color[i]}17">${icon(['book','code','people','voice','gear','chart'][i],17)}</i>${esc(d)}</button></td><td class="num">${n}</td><td class="avg" title="${full(avg)}"><div class="flex"><div class="bar"><div style="width:${100*avg/depts[0][2]}%"></div></div><strong>${money(avg)}</strong></div></td><td class="num" title="${full(med)}">${money(med)}</td><td class="num" title="${full(total)}">${pay(total)}</td><td>${icon('right',16)}</td></tr>`
 }).join('');
 $('#view').innerHTML=`<section class="tiles">${tiles}</section>
 <section class="middle"><article class="panel"><div class="panel-head"><div><h2>Hiring trend</h2><p>Click a period to filter the report</p></div><div class="toggle">${['Monthly','Quarterly'].map((v,i)=>`<button data-period="${i}" class="${i===+state.quarter?'selected':''}">${v}</button>`).join('')}</div></div><div class="chart" id="trend"></div></article>
 <article class="panel"><div class="panel-head"><div><h2>Salary bands</h2><p>Employees by annual salary</p></div></div>${donut(filtered('band'))}</article></section>
 <article class="panel"><div class="panel-head"><div><h2>Department breakdown</h2><p>Select a department to explore its team</p></div><button class="link" data-page="1">View salary ranks ${icon('right',15)}</button></div>
 <div class="tablebox"><table class="dept-table"><thead><tr><th>Department</th><th class="num">Employees</th><th>Average salary &nbsp;↓</th><th class="num">Median salary</th><th class="num">Annual payroll</th><th></th></tr></thead><tbody>${table||'<tr><td class="empty" colspan="6">No matching employees. Try clearing a filter.</td></tr>'}</tbody></table></div></article>`;
 trend($('#trend'),filtered('date'),state.quarter,true)
}
function donut(rows){
 let map=group(rows,r=>r.salary_band),n=rows.length,offset=0,legend='',arcs='';
 let count=bands.filter(b=>map.has(b)).length;
 bands.forEach((b,i)=>{
  let v=map.get(b)?.length||0,pct=n?v/n*100:0,c=color[i],active=!state.band||state.band===b;
  let tag=`data-band="${i}" data-tip="${esc(b)} · ${v} employees (${pct.toFixed(1)}%)"`;
  let gap=count>1?Math.min(.6,pct*.15):0;
  if(v)arcs+=`<circle class="arc" ${tag} fill="none" cx="100" cy="100" r="82" pathLength="100" stroke="${c}" stroke-width="24" stroke-dasharray="${pct-gap} ${100-pct+gap}" stroke-dashoffset="${-offset-gap/2}" opacity="${active?1:.23}" transform="rotate(-90 100 100)"/>`;
  offset+=pct;
  legend+=`<button ${tag} aria-pressed="${b===state.band}" style="opacity:${active?1:.55}" ${v||state.band===b?'':'disabled'}><i style="background:${c}"></i>${esc(b.replace('and above','+').replaceAll('<₹','').replace('L – ','–').replace('L +','L+'))}<b>${v}</b><small>${pct.toFixed(1)}%</small></button>`
 });
 return `<div class="donutarea"><svg class="donut" viewBox="0 0 200 200" aria-label="Salary distribution">${arcs}<text x="100" y="102" fill="#132024" font-size="30" font-weight="690" text-anchor="middle">${num(state.band?map.get(state.band)?.length||0:n)}</text><text x="100" y="123" fill="#5a6b70" font-size="12.5" text-anchor="middle">Employees</text></svg><div class="legend">${legend}</div></div>`
}
function trend(el,rows,q,interactive){
 let dates=[...new Set(months.filter(m=>!state.year||m.startsWith(state.year)).map(m=>period(m,q)))];
 let grouped=group(rows,r=>period(r.hire_date,q)),v=dates.map(d=>grouped.get(d)?.length||0);
 let w=el.clientWidth,h=el.clientHeight,l=29,r=w-19,t=24,b=h-28,dx=(r-l)/(v.length-1||1),peak=Math.max(...v);
 let step=[1,2,3,4,5,10,15,20,25,30,40,50,75,100,150].find(k=>4*k>=peak)||Math.ceil(peak/4);
 let x=i=>l+i*dx,y=value=>b-(b-t)*value/(4*step);
 let grid='',points='',line='',interval=Math.max(1,Math.ceil(v.length*58/(r-l)));
 if(!q&&v.length===36)interval=w>730?3:w>535?4:6;
 for(let j=0;j<5;j++)grid+=`<path d="M${l} ${y(j*step)}H${r}" stroke="#dfe8e7" ${j?'stroke-dasharray="4 4"':''}/><text x="${l-10}" y="${y(j*step)+4}" text-anchor="end">${j*step}</text>`;
 v.forEach((z,i)=>{
  let a=x(i),u=y(z),d=dates[i],label=q?d.slice(-2):fmt(d).slice(0,3);
  if(i%interval===0)grid+=`<text x="${a}" y="${h-4}" text-anchor="middle">${label}${state.year?'':" ’"+d.slice(2,4)}</text>`;
  line+=(i?'L':'M')+a+' '+u;
  let selected=interactive&&state.date===d,high=i===v.indexOf(peak)&&peak>0;
  let tip=(q?d:fmt(d))+' · '+z+(z===1?' hire':' hires');
  points+=`<g class="point" data-tip="${tip}" ${interactive?`role="button" tabindex="0" aria-label="${tip}" data-date="${d}"`:''}><g class="dot" opacity="${selected?1:0}"><path d="M${a} ${u}V${b}" stroke="#0f766e" stroke-dasharray="4 3"/><circle cx="${a}" cy="${u}" r="8" fill="#0d94882b"/></g><circle cx="${a}" cy="${u}" r="${high||selected?4.8:2.9}" fill="${high||selected?'#0f766e':'white'}" stroke="${high||selected?'white':'#0f766e'}" stroke-width="1.8"/>${high?`<rect x="${a-18}" width="36" y="${u-29}" height="21" rx="6" fill="#0f766e"/><text text-anchor="middle" x="${a}" y="${u-14}" font-weight="650" fill="white">${z}</text>`:''}<rect x="${Math.max(0,a-dx/2)}" y="0" width="${Math.min(dx,a+dx/2,w-a+dx/2)}" height="${b+6}" fill="transparent"/></g>`
 });
 el.innerHTML=`<svg viewBox="0 0 ${w} ${h}" aria-label="Hires over time" font-size="11" fill="#5a6b70"><defs><linearGradient id="${el.id}fade" x2="0" y2="1"><stop stop-color="#0d9488" stop-opacity=".22"/><stop offset="1" stop-color="#0d9488" stop-opacity=".01"/></linearGradient></defs>${grid}<path d="${line} L${r} ${b}H${l}Z" fill="url(#${el.id}fade)"/><path d="${line}" stroke="#0f766e" fill="none" stroke-width="2.6" stroke-linejoin="round"/>${points}</svg>`
}

function detail(d){
 let rows=filtered().filter(r=>r.department===d),[n,a,m,total]=stats(rows);
 let el=$('#drawer');
 el.innerHTML=`<div class="panel-head"><h2 id="drawerTitle">${esc(d)}</h2><button id="close" class="square" aria-label="Close details">${icon('close')}</button></div>
 <p>${esc([state.year?state.year+' hires':'All hire years',state.date,state.band].filter(Boolean).join(' · '))}</p>
 <div class="kpis">${['Employees','Mean salary','Payroll'].map((l,i)=>`<div>${l}<b>${[n,money(a),pay(total)][i]}</b></div>`).join('')}</div>
 <h3>Hiring by month</h3><div class="chart" id="detailtrend"></div>
 <h3>Highest salaries in selection</h3><div class="tablebox"><table><thead><tr><th>Employee</th><th>Salary</th><th>Rank</th><th>Dense</th></tr></thead><tbody>${rows.slice(0,5).map(r=>`<tr><td>${esc(r.employee_name)}<small>${esc(r.employee_id)}</small></td><td>${money(r.annual_inr)}</td><td>${r.salary_rank}</td><td>${r.dense_rank}</td></tr>`).join('')}</tbody></table></div>
 <button class="primary" id="explore">View all ${n} employees</button><p>Ranks use the full department. Tied salaries share a rank.</p>`;
 $('#explore').onclick=()=>change({view:1,dept:d,search:''});
 $('#close').onclick=()=>el.close();
 el.append($('#tooltip'));el.onclose=()=>{document.body.append($('#tooltip'));hide()};el.showModal();
 el.scrollTop=0;
 trend($('#detailtrend'),rows,false,false);
}
const cols={employee_name:'Employee',department:'Department',job_title:'Role',hire_date:'Hire date',annual_inr:'Annual salary',salary_rank:'Rank',dense_rank:'Dense rank'};
function rankList(){
 let k=state.sort,query=state.search.toLowerCase().trim();
 return filtered().filter(r=>[r.employee_name,r.employee_id,r.job_title].join(' ').toLowerCase().includes(query)).sort((a,b)=>
 state.dir*(typeof a[k]==='string'?a[k].localeCompare(b[k]):a[k]-b[k])||a.department.localeCompare(b.department)||a.salary_rank-b.salary_rank||a.employee_id.localeCompare(b.employee_id))
}
function ranks(){
 $('#view').innerHTML=`<div class="note"><b>How ties work</b> &nbsp; Equal salaries share a rank. RANK skips the next position (1, 1, 3). DENSE_RANK keeps it (1, 1, 2). Ranks always use the full department.</div>
 <article class="panel"><div class="panel-head"><h2>Employee directory</h2><label class="search">${icon('search',16)}<input id="search" aria-label="Search employees" placeholder="Find name, ID or role" value="${esc(state.search)}"></label></div><div id="ranktable"></div></article>`;
 $('#search').oninput=e=>{state.search=e.target.value;state.page=0;rankTable()};
 rankTable()
}
function rankTable(){
 let list=rankList(),start=state.page*12,part=list.slice(start,start+12);
 $('#ranktable').innerHTML=`<div class="tablebox"><table><thead><tr>${Object.entries(cols).map(([k,label])=>`<th><button data-sort="${k}">${label} ${state.sort===k?(state.dir>0?'↑':'↓'):'↕'}</button></th>`).join('')}</tr></thead><tbody>${part.map(r=>`<tr><td><b>${esc(r.employee_name)}</b><small>${esc(r.employee_id)}</small></td><td>${esc(r.department)}</td><td>${esc(r.job_title)}</td><td>${r.hire_date}</td><td>${full(r.annual_inr)}</td><td><span class="badge">${r.salary_rank}</span></td><td>${r.dense_rank}</td></tr>`).join('')||'<tr><td class="empty" colspan="7">No matches. Try clearing your search or filters.</td></tr>'}</tbody></table></div>
 <div class="pager">${list.length?start+1:0}–${start+part.length} of ${num(list.length)} employees<div class="flex"><button class="smallbutton" data-next="-1" ${start?'':'disabled'}>Previous</button><button class="smallbutton" data-next="1" ${start+12<list.length?'':'disabled'}>Next</button></div></div>`
}
function quality(){
 let tied=[...group(people,r=>r.department+r.annual_inr).values()].filter(a=>a.length>1);
 let dup=audit.filter(r=>r.reason==='Duplicate ID').length,future=audit.filter(r=>r.reason==='Future hire').length;
 $('#view').innerHTML=`<div class="note"><b>${num(people.length+audit.length)} source rows</b> &nbsp; → &nbsp; ${audit.length} excluded &nbsp; → &nbsp; <b>${num(people.length)} unique employees</b> in the dashboard. This page always covers the entire snapshot.</div>
 <div class="quality">${[[dup,'Duplicate IDs','Kept the latest valid update for each employee ID.'],[future,'Future hires','Excluded start dates after 31 Dec 2025.'],[tied.length,'Salary tie groups','Retained equal salaries for different employees in the same department.']].map(([v,l,t],i)=>`<article class="panel"><h3>${l}</h3><div class="value" style="color:${color[i]};margin:10px 0">${v}</div><p>${t}</p></article>`).join('')}</div>
 <article class="panel"><div class="panel-head"><h2>Excluded records</h2></div><div class="tablebox"><table><thead><tr><th>Source line</th><th>Employee ID</th><th>Reason</th><th>Hire date</th><th>Last update</th></tr></thead><tbody>${audit.map(r=>`<tr>${Object.values(r).map(v=>`<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></article>`
}
function download(){
 let list=state.view===2?audit:state.view===1?rankList():filtered();
 let keys=Object.keys((state.view===2?audit:people)[0]||{});
 let csv=[keys,...list.map(r=>keys.map(k=>r[k]))].map(row=>row.map(v=>'"'+String(v).replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n');
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download=['employees','salary-ranks','exceptions'][state.view]+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function hide(){$('#tooltip').style.display='none'}
document.addEventListener('pointermove',e=>{
 let tip=e.target.closest('[data-tip]'),box=$('#tooltip');
 if(!tip)return hide();
 box.textContent=tip.dataset.tip;box.style.display='block';
 box.style.left=Math.min(e.clientX+14,innerWidth-box.offsetWidth-12)+'px';box.style.top=Math.max(5,e.clientY-55)+'px'
});
document.addEventListener('scroll',hide,true);
document.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)&&e.target.matches('[data-date]')){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}))}});
document.addEventListener('click',e=>{
 let el=e.target.closest('button,[data-drill],[data-date],[data-band]');
 if(e.target===$('#drawer')&&e.clientX<$('#drawer').getBoundingClientRect().left)$('#drawer').close();
 if(!el)return;
 let a=el.dataset,s=state;
 if(el.id==='reset')change({dept:'',year:'',date:'',band:'',search:'',quarter:false});
 else if(el.id==='export')download();
 else if('page'in a)change({view:+a.page,search:''});
 else if(a.clear)change({[a.clear]:''});
 else if('period'in a)change({quarter:!!+a.period,date:''});
 else if('band'in a)change({band:s.band===bands[a.band]?'':bands[a.band]});
 else if(a.date)change({date:s.date===a.date?'':a.date});
 else if(a.sort){s.dir=s.sort===a.sort?-s.dir:1;s.sort=a.sort;s.page=0;rankTable()}
 else if(a.next){s.page+=+a.next;rankTable()}
 else if(el.closest('[data-drill]'))detail(el.closest('[data-drill]').dataset.drill)
});
$('#filters').onchange=e=>{let k=e.target.id;change({[k]:e.target.value,...(k==='year'?{date:''}:{})})};
window.addEventListener('resize',()=>{if(!state.view)trend($('#trend'),filtered('date'),state.quarter,true);if($('#drawer').open)trend($('#detailtrend'),filtered().filter(p=>p.department===$('#drawerTitle').textContent),false,false)});
render();
