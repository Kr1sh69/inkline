const demo=true;
const s={mode:'Stopped',stage:0,good:0,bad:0,temp:22,values:[],history:[],force:false,fault:'',
stations:[['Casting','Blank mass','kg',6.8,7.2],['CNC turning','Outer diameter','mm',299.8,300.2],['Face grinding','Thickness','mm',24.9,25.1],['Final inspection','Axial runout','mm',0.02,0.08]]};
function simulate(a){
 if(a==='reset')Object.assign(s,{mode:'Stopped',fault:'',values:[],stage:0,force:false});
 if(s.fault)return s;
 if(a==='start')s.mode='Running';
 if(a==='stop')s.mode='Stopped';
 if(a==='jam'){s.mode='Fault';s.fault='Workpiece transfer jam. Reset to clear the station.'}
 if(a==='reject')s.force=true;
 if(a)return s;
 s.temp+=((s.mode==='Running'?38:22)-s.temp)*.12;
 if(s.mode!=='Running')return s;
 const [,,,lo,hi]=s.stations[s.stage];
 s.values.push(+(s.force||Math.random()<.04?hi+.25*(hi-lo):lo+Math.random()*(hi-lo)).toFixed(3));
 s.force=false;
 if(++s.stage===4){
 const reason=s.values.map((v,i)=>{
 const [name,m,u,l,h]=s.stations[i];return v<l||v>h?name+' · '+m+' '+v+' '+u+' outside '+l+'–'+h+' '+u:''}).filter(Boolean).join(' / ');
 if(reason)s.bad++;else s.good++;
 s.history.unshift({id:s.good+s.bad,reason,values:s.values,time:new Date().toISOString().slice(11,19)});
 s.history=s.history.slice(0,10);s.stage=0;s.values=[];
 }
 return s
}
