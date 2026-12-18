const el=id=>document.getElementById(id);
if(demo){
 el('source').textContent='BROWSER DEMO / LINE 01';
 el('link').href='index.html';el('link').target='_self';el('link').textContent='Project ↗';
}
function render(s){
 const total=s.good+s.bad,run=s.mode==='Running';
 el('mode').textContent=s.mode;el('mode').className='chip '+s.mode;
 el('metrics').innerHTML=['Completed','Accepted','Rejected','Spindle temperature'].map((name,i)=>
 '<div class="tile">'+name+'<strong>'+[total,s.good,s.bad,s.temp.toFixed(1)+' °C'][i]+'</strong></div>').join('');
 el('part').textContent='UNIT '+String(total+1).padStart(4,'0');
 el('stations').innerHTML=s.stations.map(([name,metric,unit,min,max],i)=>
 '<div class="station '+(s.stage===i&&run?'active':'')+'"><em>0'+(i+1)+' · '+(i<s.stage?'Measured':s.stage===i?(run?'Active':s.mode):'Waiting')+'</em><div class="art"><div class="piece p'+i+'"></div></div><b>'+name+'</b><span>'+metric+' '+(s.values[i]??(min+'–'+max))+' '+unit+'</span></div>').join('');
 el('message').textContent=s.error||s.fault||(s.force?'Next measurement will exceed the upper limit.':'');
 el('db').textContent=demo?'Browser simulation · No external database':'InfluxDB · '+s.db;
 el('start').disabled=run||!!s.fault;el('stop').disabled=el('jam').disabled=!run;el('reject').disabled=!run||s.force;
 el('log').innerHTML=s.history.map(x=>'<div class="entry"><strong>#'+String(x.id).padStart(4,'0')+'</strong><time>'+x.time+'</time><span class="result '+(x.reason?'fail">Rejected':'pass">Accepted')+'</span><span>'+(x.reason||x.values.map((v,i)=>v+' '+s.stations[i][2]).join(' · '))+'</span></div>').join('')||'<div class="pad">No completed discs yet. Start the line to inspect the first unit.</div>';
}
let queue=Promise.resolve(), polling=false;
function update(action){
 if(demo)return render(simulate(action));
 if(!action&&polling)return;
 if(!action)polling=true;
 queue=queue.then(async()=>{
 const r=await fetch('/api/'+(action||'state'),action?{method:'POST',headers:{'X-DiscLine':'control'}}:{});
 render(await r.json())
 }).catch(()=>{el('mode').textContent='Disconnected';el('message').textContent='Python server unavailable. Reconnecting…'}).finally(()=>{if(!action)polling=false});
}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>update(b.id));
update();setInterval(()=>update(),demo?1000:500);
