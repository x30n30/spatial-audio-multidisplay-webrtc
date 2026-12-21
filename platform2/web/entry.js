'use strict';
const ui=q=>document.querySelector(q);
const endpoint=async(op,data={})=>{
 const r=await fetch('api/'+op,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 const j=await r.json();if(!r.ok)throw Error(j.error||'Please try again.');return j
};
const quality={lost:0,audio:0,hidden:0,device:0,windows:0,frames:0,gap:0};
document.addEventListener('visibilitychange',()=>{if(document.hidden)quality.hidden++});
navigator.mediaDevices?.addEventListener('devicechange',()=>quality.device++);
let info,kind='demo',token='',previous,source=new URLSearchParams(location.search).get('src')||'direct';
if(!['campus','cafe','online','lab','direct','demo'].includes(source))source='direct';
const key=()=>Array.from(crypto.getRandomValues(new Uint8Array(24)),b=>b.toString(16).padStart(2,'0')).join('');
function openSetup(){
 ui('#welcome').hidden=true;ui('#setup').hidden=false;ui('#stop').textContent=kind==='demo'?'Leave demo':'Leave session';ui('#stop').hidden=false;
 ui('#demo').hidden=kind!=='demo'&&kind!=='development'&&previous?.tracked!==false;
 if(previous?.tracked===false)ui('#ready').hidden=true;
 ui('#explain').textContent=kind==='demo'?'No answers or participant record. Select a preview or enable local head tracking.':'Check your headphones. Look straight ahead to calibrate. Each submitted page saves automatically.';
}
function report(e){ui('#message').textContent=e.message}
async function recover(withdraw){
 const k=ui('#recover').value.trim();
 if(withdraw){
  if(!confirm('Remove your saved answers and close this session?'))return;
  await endpoint('withdraw',{token:k});ui('#message').textContent='Withdrawal recorded. Answers removed from the live study database.';return
 }
 previous=await endpoint('resume',{token:k});
 if(!['ACTIVE','INTERRUPTED'].includes(previous.status))throw Error('Session status: '+previous.status+'. It cannot be resumed.');
 kind='resume';token=k;openSetup();
}
async function allocate(tracked,layout){
 if(kind==='demo')return null;
 const equipment=Object.fromEntries([...ui('#equipment').querySelectorAll('select')].map(e=>[e.name,e.value]));
 const d=kind==='resume'?await endpoint('resume',{token}):await endpoint('join',{version:info.version,token,source,equipment,checked:true,consent:ui('#agree').checked,tracked,ticket:ui('#ticket').value.trim()});
 if(!['ACTIVE','INTERRUPTED'].includes(d.status))throw Error('This session is already closed.');
 ui('#receipt').hidden=false;ui('#receipt summary').textContent=d.code+' · Keep your private recovery key';
 ui('#private').textContent=token;
 return d;
}
async function checkpoint(trial,answer,ctx,layout,invert,windows){
 const q={...quality,layout,rate:ctx.sampleRate,invert:Number(invert)};
 if(windows.some(w=>w.closed))q.windows++;
 const result=await endpoint('answer',{trial,token,answer,quality:q});
 for(const k in quality)quality[k]=0;
 if(result.next!==trial+1)throw Error('This session advanced elsewhere. Resume from the welcome page.');
 return result;
}
async function entry(){
 ui('#setup').hidden=true;ui('#stop').hidden=true;ui('h1').textContent='Can you hear where I am?';ui('#step').textContent='SPATIAL AUDIO  /  LISTENING STUDY';
 ui('#try').onclick=()=>{kind='demo';previous=null;token='';openSetup()};
 ui('#resume').onclick=()=>recover(false).catch(report);
 ui('#withdraw').onclick=()=>recover(true).catch(report);
 ui('#ticketCheck').onclick=async()=>{
  try{
   const r=await endpoint('invitation',{ticket:ui('#ticket').value.trim()});kind=r.env;
   ui('#ticket').readOnly=true;ui('#ticketCheck').hidden=true;
   ui('#take').hidden=false;ui('#take').textContent='Begin '+kind+' setup';ui('#take').click();
  }catch(e){report(e)}
 };
 info=await endpoint('info');
 ui('#availability').textContent=info.enabled.remote?'Remote enrolment is open':'Remote enrolment is paused. You can still try the demonstration.';
 ui('#take').hidden=!info.enabled.remote||source==='demo';
 for(const [name,opts] of Object.entries(info.equipment)){
  const l=document.createElement('label');l.textContent=({headphones:'Headphones',connection:'Connection',screens:'Display setup',noise:'Room',distance:'Distance to screen'})[name];
  const s=document.createElement('select');s.name=name;s.required=true;s.add(new Option('Select…',''));
  opts.forEach(o=>s.add(new Option(o,o)));l.append(s);ui('#equipment').append(l)
 }
 ui('#take').onclick=()=>{
  if(kind==='demo')kind='remote';
  ui('#consent').hidden=false;ui('#startOptions').hidden=true;
  ui('#notice').textContent=kind==='development'?'Development rehearsal only. Use synthetic responses. Records are stored separately and excluded from research.':info.notice;
 };
 ui('#consent').onsubmit=e=>{e.preventDefault();token=key();openSetup()};
}
