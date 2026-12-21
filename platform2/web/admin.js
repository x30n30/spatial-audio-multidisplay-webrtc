'use strict';
const $=q=>document.querySelector(q);
let key='',data;
async function api(op,args={}){
 const r=await fetch('../api/'+op,{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify(args)});
 if(!r.ok)throw Error((await r.json()).error);
 return op==='csv'?r.text():r.json()
}
const error=e=>$('#error').textContent=e.message;
function el(tag,parent,txt='',cls=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=txt;parent.append(e);return e
}
function button(parent,label,fn){
 const b=el('button',parent,label);b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){error(e)}finally{b.disabled=false}}
}
function review(s){
 const area=$('#review');area.replaceChildren();el('h3',area,s.code+' · '+s.status);
 const {answers,...rest}=s;
 el('pre',area,JSON.stringify({...rest,technical:answers?.map(a=>a.quality)},null,2));
 if(['ABANDONED','WITHDRAWN'].includes(s.status))return;
 const row=el('div',area,'','buttons');
 for(const [label,decision,reason] of [['Technical exclusion','INVALID','technical'],['Protocol exclusion','INVALID','protocol'],['Duplicate','DUPLICATE','duplicate'],['Accept after review','COMPLETED','verified']]){
  if((s.answers?.length||0)<7&&decision!=='INVALID')continue;
  button(row,label,async()=>{if(confirm(label+' for '+s.code+'?')){await api('review',{code:s.code,decision,reason});await refresh()}})
 }
}
function draw(){
 const env=$('#env').value;
 const all=data.sessions.filter(s=>s.env===env&&s.version===data.version);
 const tally=values=>values.reduce((o,v)=>{o[v]=(o[v]||0)+1;return o},{});
 const fmt=o=>Object.entries(o).map(([k,v])=>k+' '+v).join('   ·   ')||'—';
 const m=$('#metrics');m.replaceChildren();el('b',m,all.length+' sessions');
 el('p',m,fmt(tally(all.map(s=>s.status))));
 const pool=all.filter(s=>['COMPLETED','QUALITY_FLAGGED','ACTIVE','INTERRUPTED'].includes(s.status));
 el('p',m,'Reserved or completed · '+fmt(tally(pool.map(s=>s.order))));
 el('p',m,'Headphones · '+fmt(tally(all.flatMap(s=>s.equipment?[s.equipment.headphones]:[]))));
 el('p',m,'Recruitment · '+fmt(tally(all.map(s=>s.source))));
 $('#review').replaceChildren();const table=$('table');table.replaceChildren();const header=el('tr',table);
 for(const n of ['Code','Source','Order','Target','Saved','Status','Flags'])el('th',header,n);
 for(const s of all.reverse()){
  const row=el('tr',table);button(el('td',row),s.code,()=>review(s));
  for(const v of [s.source,s.order,'LCR'[s.target],(s.answers?.length||0)+'/7',s.status,s.flags?.join(', ')||'—'])el('td',row,v)
 }
}
async function refresh(){
 data=await api('dashboard');$('#error').textContent='';$('#desk').hidden=false;$('#login').hidden=true;
 $('#version').textContent='Study '+data.version+' · '+(data.notice?'Information sheet configured':'Research locked until an approved information sheet is configured');
 const gates=$('#gates');gates.replaceChildren();
 for(const env of ['remote','lab','development']){
  const enabled=!!data.enabled[env],row=el('div',gates,'','buttons');
  el('b',row,env.toUpperCase()+' · '+(enabled?'open':'paused'));
  if(data.notice||env==='development'||enabled)button(row,enabled?'Pause':'Open',async()=>{
   if(!enabled&&env!=='development'&&!confirm('Open approved recruitment for '+env+'?'))return;
   await api('gate',{env,enabled:!enabled});await refresh()
  });
  if(enabled&&env!=='remote')button(row,'New invitation',async()=>$('#ticket').textContent=env+' • '+(await api('ticket',{env})).ticket)
 }
 const qr=$('#qr');qr.replaceChildren();
 for(const src of ['campus','cafe','online','lab','demo']){
  const a=el('a',qr,src+' QR · '+data.public+'?src='+src);a.href='../qr/'+src+'.png';a.download=src+'.png'
 }
 draw()
}
$('#login').onsubmit=e=>{e.preventDefault();key=$('#key').value;$('#key').value='';refresh().catch(error)};
$('#refresh').onclick=()=>refresh().catch(error);$('#env').onchange=draw;
$('#lock').onclick=()=>location.reload();
for(const ext of ['csv','json'])$('#'+ext).onclick=async()=>{
 try{const content=await api(ext),a=document.createElement('a');a.href=URL.createObjectURL(new Blob([ext==='csv'?content:JSON.stringify(content,null,2)]));a.download='sessions-'+Date.now()+'.'+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}catch(e){error(e)}
};
