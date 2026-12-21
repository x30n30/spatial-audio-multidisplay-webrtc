'use strict';
(()=>{
const $=q=>document.querySelector(q), body=$('#body'), panels=$('#panels'), video=$('video');
const slots=['Left','Centre','Right'], modes=['ABC','ACB','BAC','BCA','CAB','CBA'];
const questions=[
 [['Who suggested mushrooms?',2],['Who offered to bring drinks?',1]],
 [['Who mentioned rain first?',0],['Who suggested the beach?',2]],
 [['Who lost the keys?',2],['Who mentioned the coffee machine?',1]]
];
const rec={version:'pilot-2',fixture:true,started:new Date().toISOString(),answers:[],events:[],layout:'panel',angles:[-45,0,45],radius:0.5};
let ctx,stream,tracker,last=-Infinity,yaw=0,base=0,windows=[],timer,ended=false,track=false,playing=false,active;
let clips,ir,pan,gains,trial=0,order,target,topics,untracked=false,calibrated=false;
const t=()=>Math.round(performance.now()), log=(event,value)=>rec.events.push({time:t(),event,value});
function heading(n,label,title){$('progress').value=n;$('#step').textContent=label;$('h1').textContent=title;body.replaceChildren();$('#error').textContent=''}
heading(0,'EQUIPMENT CHECK','Listen to a short meeting');
function fail(e){$('#error').textContent=e.message||String(e);console.error(e)}
function cue(slot){
 [...panels.children].forEach((el,i)=>el.classList.toggle('on',i===slot));
 windows.forEach((w,i)=>{if(!w.closed)w.document.querySelector('.panel')?.classList.toggle('on',i===slot)});
}
panels.innerHTML=slots.map(n=>'<div class="panel">'+n+'</div>').join('');
function closeWindows(){windows.forEach(w=>w.close());windows=[]}
$('#screens').onclick=()=>{
 closeWindows();
 for(let i=0;i<3;i++){
  const w=window.open('','_blank','popup,width=550,height=430');
  if(!w){closeWindows();$('#layout').textContent='Pop-ups blocked. Using the three panels here.';rec.layout='panel';return}
  windows.push(w);w.document.title=slots[i];
  const css=w.document.createElement('link');css.rel='stylesheet';css.href=new URL('style.css',location.href);w.document.head.append(css);
  w.document.body.className='remote';w.document.body.innerHTML=panels.children[i].outerHTML;
 }
 rec.layout='windows';$('#layout').textContent='Move each labelled window to its display. Keep the controls accessible.';
};
const fresh=()=>!track||t()-last<650;
function stopSound(){playing=false;if(active){active.stop();active=null}cue(-1)}
function close(){ended=true;stopSound();clearInterval(timer);tracker?.stop();stream?.getTracks().forEach(x=>x.stop());closeWindows();ctx?.close();$('#status').textContent='Camera and audio off'}
window.addEventListener('pagehide',close,{once:true});
$('#stop').onclick=()=>{if(token&&!ended&&!confirm('Keep your key before leaving. Submitted pages remain saved. Leave now?'))return;close();location.replace('./')};
function graph(){
 pan=ctx.createPanner();pan.panningModel='HRTF';pan.refDistance=1;
 const con=ctx.createConvolver();con.buffer=ir;
 gains=Array.from({length:3},()=>{const g=ctx.createGain();g.gain.value=0;g.connect(ctx.destination);return g});
 pan.connect(gains[1]);pan.connect(con);con.connect(gains[2]);
}
function mix(mode){
 const v={A:[1,0,0],B:[0,1,0],C:[0,.95,.05]}[mode],now=ctx.currentTime;
 gains.forEach((g,i)=>{const a=g.gain;a.cancelScheduledValues(now);a.setValueAtTime(a.value,now);a.linearRampToValueAtTime(v[i],now+.045)});
}
async function load(file,hash){
 const r=await fetch(file);if(!r.ok)throw Error('Missing '+file);
 const b=await r.arrayBuffer();
 const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
 if(h!==hash)throw Error('Unexpected file '+file);
 return ctx.decodeAudioData(b);
}
async function setup(useCamera){
 try{
 $('#error').textContent='';$('#demo').disabled=$('#ready').disabled=true;
 order='ABC';target=1;topics=[0,1,2];
 track=useCamera;ctx=new AudioContext();ctx.onstatechange=()=>{if(playing&&ctx.state!=='running')quality.audio++};await ctx.resume();
 $('#meter').textContent='Checking recordings…';
 clips=await (await fetch('sound/lines.json')).json();
 if(clips.map(a=>a.length).join()!=='1,3,6,6,6')throw Error('Incomplete scene list');
 await Promise.all(clips.flat().map(async u=>u.audio=await load('sound/'+u.file,u.sha)));
 ir=await load('ir.wav','96dc2f307d90d86f2ca3955914bbfb2f6f2066d59ce0af1528a49fd678dfb138');graph();
 if(useCamera){
  $('#meter').textContent='Allow the camera and face the centre screen.';
  stream=await navigator.mediaDevices.getUserMedia({video:true,audio:false});
  if(ended){stream.getTracks().forEach(x=>x.stop());return}
  video.srcObject=stream;video.classList.add('live');await video.play();
  tracker=new CameraHeadTracker({FaceMeshClass:FaceMesh});
  $('#invert').onchange=()=>{tracker.mirroredInput=$('#invert').checked;last=-Infinity};
  tracker.onHeadAngle=az=>{
   if(calibrated){quality.frames++;quality.gap=Math.max(quality.gap,t()-last)}
   yaw=az>180?az-360:az;last=t();
   const a=(yaw-base)*Math.PI/180;
   ctx.listener.forwardX.value=Math.sin(a);ctx.listener.forwardZ.value=-Math.cos(a);
  };
  await tracker.start(video);
 }else{$('#mirror').hidden=true;$('#go').textContent='Start fixed-head preview'}
 $('#checks').hidden=false;
 timer=setInterval(()=>{
  const ok=fresh();$('#go').disabled=allocating||!heard.every(Boolean)||!ok||!$('#ears').checked;
  $('#meter').textContent=!track?'Preview only • yaw fixed at zero':ok?'Yaw '+yaw.toFixed(1)+'° • turn right to check the sign':'Waiting for face landmarks. Look straight ahead in even light.';
  $('#status').textContent=!track?'Fixed-head preview':ok?'Tracking active':'Face tracking lost';
  if(calibrated&&playing&&!ok&&!untracked){untracked=true;quality.lost++;log('tracking loss',trial)}
 },120);
 }catch(e){if(ctx){close();$('#meter').textContent='Reload the page to retry or choose preview.'}fail(e)}
}
$('#ready').onclick=()=>setup(true);$('#demo').onclick=()=>setup(false);
let allocating=false;const heard=[false,false];
for(const [i,id] of ['#left','#right'].entries())$(id).onclick=async()=>{
 await ctx.resume();const o=ctx.createOscillator(),g=ctx.createGain(),p=ctx.createStereoPanner();
 p.pan.value=i?1:-1;const a=ctx.currentTime;o.frequency.value=i?554:440;
 g.gain.setValueAtTime(0,a);g.gain.linearRampToValueAtTime(.08,a+.02);g.gain.setValueAtTime(.08,a+.5);g.gain.linearRampToValueAtTime(0,a+.55);
 o.connect(g).connect(p).connect(ctx.destination);o.start();o.onended=()=>heard[i]=true;o.stop(a+.56);
};
function showPanels(v){panels.hidden=!v||windows.length===3}
function canStart(){
 if(!fresh())throw Error('Wait for a tracked face before playback.');
 if(windows.some(w=>w.closed))throw Error('Display closed. End and restart the rehearsal.');
}
function source(u,slot,loop){
 const a=(slot-1)*Math.PI/4;pan.positionX.value=.5*Math.sin(a);pan.positionZ.value=-.5*Math.cos(a);
 const s=ctx.createBufferSource();s.buffer=u.audio;s.loop=loop;s.connect(pan);s.connect(gains[0]);active=s;cue(slot);return s;
}
async function play(scene,mode){
 canStart();playing=true;untracked=false;showPanels(true);await ctx.resume();mix(mode);
 log('play',{scene,mode});const lines=clips[scene];
 for(const u of lines){
  if(ended)return;
  const s=source(u,scene===0?target:u.slot,false);
  await new Promise(resolve=>{s.onended=resolve;s.start(ctx.currentTime+.06)});
  if(ended)return;
  active=null;cue(-1);
  if(u!==lines.at(-1))await new Promise(r=>setTimeout(r,300));
 }
 playing=false;showPanels(false);
}
function action(label,fn,el=body){
 const b=document.createElement('button');b.textContent=label;el.append(b);
 b.onclick=async()=>{b.disabled=true;try{await fn(b)}catch(e){fail(e)}finally{b.disabled=false}};
 return b;
}
function prompt(text){const p=document.createElement('p');p.textContent=text;body.append(p)}
const seven=['1','2','3','4','5','6','7'];
function form(fields,next){
 const f=document.createElement('form');body.append(f);
 for(const [k,q,opts] of fields){
  const group=document.createElement('fieldset');group.innerHTML='<legend>'+q+'</legend>';
  opts.forEach((v,i)=>{const l=document.createElement('label');l.className='option';const r=document.createElement('input');r.type='radio';r.name=k;r.value=v;r.required=true;l.append(r,' '+v);group.append(l)});f.append(group);
 }
 const b=document.createElement('button');b.textContent='Continue';f.append(b);
 f.onsubmit=async e=>{
  e.preventDefault();if(b.disabled)return;b.disabled=true;
  try{
   const result=await checkpoint(trial,Object.fromEntries(new FormData(f)),ctx,rec.layout,$('#invert').checked,windows);
   trial=result.next;next();scrollTo(0,0);
  }catch(e){fail(e);b.disabled=false}
 };
}
$('#go').onclick=async()=>{
 try{canStart();if(track){if(!tracker.calibrate())throw Error('Look ahead and try again.');base=yaw}
 allocating=true;$('#go').disabled=true;
 const allocated=await allocate(track,rec.layout);
 if(ended)return;
 if(allocated){
  const i=allocated.cell;order=modes[i%6];target=Math.floor(i/6);topics=[0,1,2].map(j=>(j+target+i%3)%3);trial=allocated.next;
 }
 calibrated=true;rec.neutral=base;rec.invert=$('#invert').checked;$('#setup').hidden=true;
 if(kind==='demo'){compare();return}
 if(trial>0){round();return}
 heading(1,'PRACTICE','Meet the three voices');prompt('Listen at a comfortable volume. No answers are recorded in practice.');
 action('Play practice',async()=>{await play(1,'A');if(!ended)round()});
 }catch(e){allocating=false;fail(e)}
};
function round(){
 if(trial===6)return compare();
 $('#receipt').open=false;
 const perception=trial<3,i=trial%3,mode=order[i],topic=topics[i];
 heading(trial+2,(perception?'LOCATION':'CONVERSATION')+'   /   '+(i+1)+' of 3',perception?'Where do you hear the voice?':'Follow the conversation');
 prompt(perception?'Face forward. Turn gently when asked, then return to centre.':'Listen for who says what. Two short questions follow.');
 action('Play sample',async b=>{
  await play(perception?0:topic+2,mode);if(ended)return;
  if(untracked){prompt('Tracking was interrupted. Face the camera and repeat the sample.');return}
  body.replaceChildren();
  form(perception?[
   ['location','Where did the voice seem to come from?',['Inside head','Near ears','Between me and screen','At screen','Beyond screen','Unsure']],
   ['natural','Naturalness · 1 artificial to 7 natural',seven],
   ['stable','Stability during movement · 1 drifting to 7 fixed',[...seven,'Unsure']]
  ]:[...questions[topic].map(([q],j)=>['speaker'+j,q,[...slots,'Unsure']]),
   ['follow','Following the conversation · 1 difficult to 7 easy',seven],['distinguish','Telling voices apart · 1 difficult to 7 easy',seven]],round);
 });
}
function compare(){
 heading(8,'DIRECT COMPARISON','Switch while the voice continues');
 prompt('Try all three samples. Switch at any time or replay the same phrase from the start.');
 const row=document.createElement('div');row.className='buttons';body.append(row);
 const labels=['Sample 1','Sample 2','Sample 3'],seen=new Set();let selected=0;
 const choose=i=>{
  canStart();ctx.resume();selected=i;mix(order[i]);log('switch',i);
  if(!playing){playing=true;showPanels(true);source(clips[0][0],target,true).start(ctx.currentTime+.06)}
  [...row.children].forEach((b,j)=>b.classList.toggle('current',j===i));seen.add(i);done.disabled=seen.size!==3;
 };
 labels.forEach((l,i)=>action(l,()=>choose(i),row));
 const actions=document.createElement('div');actions.className='buttons';body.append(actions);
 action('Replay',()=>{stopSound();choose(selected)},actions);action('Stop',()=>{stopSound();showPanels(false)},actions);
 const done=action('Give preference',()=>{
  stopSound();showPanels(false);heading(9,'FINAL CHOICE','Which would you use?');
  const pref=[...labels,'No preference','None acceptable'];
  form([['natural','Most natural',pref],['preferred','Preferred for meetings',pref],
   ['use','Would you use it regularly?',['Yes','Maybe','No']],
   ['comfort','Did you experience discomfort?',['Yes','No','Unsure']],
   ['camera','Would you accept local camera tracking?',['Yes','Maybe','No']]],finish)
 },actions);done.disabled=true;done.hidden=kind==='demo';
 if(kind==='demo')prompt('Demo only · 1 centred, 2 tracked, 3 tracked with short reflections. In preview the head stays fixed. No answers are saved.');
}
function finish(){
 close();heading(10,'STUDY COMPLETE','Thank you for listening');
 prompt('Your responses have been saved. Keep your recovery key private if you may want to withdraw.');
 $('#stop').textContent='Leave session';
}
entry().catch(report);
})();
