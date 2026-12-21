'use strict';
const Profiles=(()=>{
 const key='aau930-library-v1';
 function validate(p){
  const valid=(v,a,b)=>Number.isFinite(v)&&v>=a&&v<=b;
  if(!p||typeof p.name!=='string'||!p.name.trim()||p.name.length>60||
     typeof p.notes!=='string'||p.notes.length>500||![0,1,2].includes(p.mode)||![0,1,2].includes(p.place)||
     ![20,40,60,80].includes(p.duration)||!valid(p.mix,0,10)||!valid(p.radius,30,50)||
     !valid(p.smooth,0,200)||!valid(p.jitter,0,3)||typeof p.tracking!=='boolean'||typeof p.mirror!=='boolean'||
     ![0,1,2,3,4,5].includes(p.rating))throw Error('Invalid listening preset.');
  return Object.fromEntries('name notes rating mode place duration mix radius smooth jitter tracking mirror'.split(' ').map(k=>[k,p[k]]));
 }
 function read(){return JSON.parse(localStorage.getItem(key)||'[]').map(validate)}
 function write(list){localStorage.setItem(key,JSON.stringify(list.map(validate)))}
 function add(list){
  if(!Array.isArray(list)||!list.length||list.length>100)throw Error('Choose a preset library with 1–100 entries.');
  const current=read();
  for(const item of list.map(validate)){
   if(current.some(p=>p.name===item.name))throw Error('Name already used: '+item.name);
   current.push(item)
  }
  write(current)
 }
 function filter(prev,x,dt,tau,threshold){
  const d=x-prev;
  return Math.abs(d)<threshold?prev:prev+d*(tau&&dt?1-Math.exp(-dt/tau):1)
 }
 function impulse(ctx,original,n){
  if(n===40||n===80)return original;
  const ir=ctx.createBuffer(original.numberOfChannels,Math.round(n*ctx.sampleRate/1000),ctx.sampleRate);
  for(let c=0;c<ir.numberOfChannels;c++){
   const a=ir.getChannelData(c);a.set(original.getChannelData(c).subarray(0,a.length));
   const fade=Math.round(ctx.sampleRate*.003);
   for(let i=0;i<fade;i++)a[a.length-1-i]*=i/fade
  }
  return ir
 }
 return {read,write,add,validate,filter,impulse}
})();
