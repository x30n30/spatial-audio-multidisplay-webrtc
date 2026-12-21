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
function results(all,env){
 const root=$('#results');root.replaceChildren();
 const done=all.filter(s=>s.status==='COMPLETED'&&s.answers?.length===7);
 const n=done.length;
 const stats=el('div',root,'','stats');
 for(const [label,value] of [['Sessions',all.length],['In progress',all.filter(s=>['ACTIVE','INTERRUPTED'].includes(s.status)).length],['Needs review',all.filter(s=>s.status==='QUALITY_FLAGGED').length],['Included',n]]){
  const card=el('div',stats);el('small',card,label);el('strong',card,String(value))
 }
 if(env==='development')el('p',root,'Development rehearsals only · Exclude from research findings.','warning');
 if(!n){el('p',root,'No completed sessions for this selection. Results appear when all seven forms are saved and any quality flags have been reviewed.');return}
 el('p',root,'Completed sessions only, including accepted reviews. Each sample is mapped through the listener’s playback order. Counts describe this selection only.');
 const names=['A · Centred','B · Tracked','C · Tracked + reflections'];
 const cards=el('div',root,'','charts');
 function chart(title){
  const card=el('section',cards);el('h3',card,title);return card
 }
 function bar(card,label,count,total,i){
  const line=el('div',card,'','resultLine');
  el('span',line,label);el('strong',line,count+' / '+total);
  const rail=el('div',line,'','rail');const fill=el('div',rail);
  fill.style.width=(100*count/total)+'%';fill.style.background=['#16627e','#007963','#8552a0'][i]||'#697c85'
 }
 for(const [key,title] of [['preferred','Preferred for meetings'],['natural','Most natural voice']]){
  const card=chart(title);
  const votes=done.map(s=>{
   const answer=s.answers[6].response[key];
   return answer.startsWith('Sample ')?s.order[Number(answer.slice(-1))-1]:answer
  });
  [...names,'No preference','None acceptable'].forEach((label,i)=>bar(card,label,votes.filter(v=>v===(i<3?'ABC'[i]:label)).length,n,i))
 }
 const accuracy=chart('Correct speaker identifications');
 const location=chart('Voice heard at the screen');
 const more=el('details',root);el('summary',more,'Locations and ratings by condition');
 const grid=el('div',more,'','charts');
 names.forEach((name,i)=>{
  const pair=done.map(s=>{
   const j=s.order.indexOf('ABC'[i]);return [s.answers[j].response,s.answers[j+3]]
  });
  bar(accuracy,name,pair.reduce((sum,p)=>sum+p[1].correct,0),2*n,i);
  bar(location,name,pair.filter(p=>p[0].location==='At screen').length,n,i);
  const card=el('section',grid);el('h3',card,name);
  for(const label of ['Inside head','Near ears','Between me and screen','At screen','Beyond screen','Unsure']){
   bar(card,label,pair.filter(p=>p[0].location===label).length,n,i)
  }
  el('h4',card,'Median rating · 1–7');
  for(const [key,label] of [['natural','Naturalness'],['stable','Stability'],['follow','Ease of following'],['distinguish','Voice distinction']]){
   const vals=pair.map(([p,c])=>Number(p[key]??c.response[key])).filter(Number.isFinite).sort((a,b)=>a-b);
   const k=vals.length,mid=k? (vals[Math.floor((k-1)/2)]+vals[Math.floor(k/2)])/2:'—';
   el('p',card,label+' · '+mid+' (n = '+k+')')
  }
 });
 el('small',accuracy,'Two questions per condition. Unsure counts as incorrect. The task includes visual cues.');
 el('small',location,'Only “At screen” counts here. See the full distribution below.');
 const feedback=el('div',root,'','charts');
 for(const [key,title] of [['use','Would use regularly'],['camera','Accepts camera tracking'],['comfort','Reported discomfort']]){
  const card=el('section',feedback);el('h3',card,title);
  for(const label of ['Yes','No',key==='comfort'?'Unsure':'Maybe'])bar(card,label,done.filter(s=>s.answers[6].response[key]===label).length,n)
 }
 el('small',more,'Unsure is excluded from numeric medians. Each n counts numeric responses.');
}

function draw(){
 const env=$('#env').value;
 const all=data.sessions.filter(s=>s.env===env&&s.version===$('#build').value);
 results(all,env);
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
const ticketField=$('#ticket');
ticketField.onclick=()=>ticketField.select();
$('#copyTicket').onclick=async()=>{
 ticketField.focus();ticketField.select();
 try{
  await navigator.clipboard.writeText(ticketField.value);
  $('#copyResult').textContent='Copied';
 }catch{
  $('#copyResult').textContent='Code selected. Press Ctrl+C or ⌘C.';
 }
};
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
  if(enabled&&env!=='remote')button(row,'New invitation',async()=>{
   ticketField.value=(await api('ticket',{env})).ticket;
   $('#inviteLabel').textContent=env.toUpperCase()+' · One-use invitation';
   $('#copyResult').textContent='';
   $('#inviteBox').hidden=false;
   ticketField.focus();ticketField.select()
  })
 }
 const qr=$('#qr');qr.replaceChildren();
 for(const src of ['campus','cafe','online','lab','demo']){
  const a=el('a',qr,src+' QR · '+data.public+'?src='+src);a.href='../qr/'+src+'.png';a.download=src+'.png'
 }
 const builds=$('#build'),previous=builds.value;
 builds.replaceChildren();
 for(const v of new Set([data.version,...data.sessions.map(s=>s.version)])){
  el('option',builds,(v===data.version?'Current · ':'Earlier · ')+v).value=v
 }
 if([...builds.options].some(o=>o.value===previous))builds.value=previous;
 builds.onchange=draw;
 draw()
}
$('#login').onsubmit=e=>{e.preventDefault();key=$('#key').value;$('#key').value='';refresh().catch(error)};
$('#refresh').onclick=()=>refresh().catch(error);$('#env').onchange=draw;
$('#lock').onclick=()=>location.reload();
for(const ext of ['csv','json'])$('#'+ext).onclick=async()=>{
 try{const content=await api(ext),a=document.createElement('a');a.href=URL.createObjectURL(new Blob([ext==='csv'?content:JSON.stringify(content,null,2)]));a.download='sessions-'+Date.now()+'.'+ext;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}catch(e){error(e)}
};
const room=$('#studio');
let media=[];
room.onclose=()=>{
 room.querySelector('iframe')?.contentWindow.shutdown?.();
 room.replaceChildren();media.forEach(url=>URL.revokeObjectURL(url));media=[];
};
$('#tune').onclick=async function(){
 this.disabled=true;this.textContent='Loading chapter…';
 try{
  async function get(name){
   const r=await fetch('tuning/'+name,{headers:{Authorization:'Bearer '+key}});
   if(!r.ok)throw Error('Could not load '+name+'. Check the installation and researcher key.');
   return r
  }
  const [html,chapter,longIR]=await Promise.all(['room.html','chapter.wav','ir_80ms.wav'].map(get));
  for(const r of [chapter,longIR])media.push(URL.createObjectURL(await r.blob()));
  const frame=el('iframe',room);frame.title='Research tuning room';
  frame.srcdoc=(await html.text()).replace('CHAPTER_URL',media[0]).replace('LONG_IR_URL',media[1]);
  room.showModal()
 }catch(e){error(e)}finally{this.disabled=false;this.textContent='Tuning room'}
};
