// The listener owns these controls. Presets never move peers between displays.
const profileList=document.getElementById('profiles');
const profileMessage=document.getElementById('profile-message');
let currentProfile=null,prevTime=0,localYaw=0;
function meetingYaw(az){
 const p=currentProfile;
 if(!p)return az;
 if(!p.tracking)return 0;
 const now=performance.now();
 localYaw=Profiles.filter(localYaw,az>180?az-360:az,prevTime?now-prevTime:0,p.smooth,p.jitter);
 prevTime=now;return localYaw
}
function refreshProfiles(){
 const previous=profileList.value;
 profileList.replaceChildren(new Option('Study defaults',''));
 for(const p of Profiles.read())profileList.add(new Option(p.name,p.name));
 if([...profileList.options].some(o=>o.value===previous))profileList.value=previous
}
async function setMeetingProfile(name){
 const p=name?Profiles.read().find(item=>item.name===name):null;
 if(name&&!p)throw Error('Preset unavailable');
 currentProfile=p;prevTime=localYaw=0;
 invertYaw.checked=!!p?.mirror;applyCameraDirection();
 distanceEl.value=(p?.radius??50)/100;distanceEl.dispatchEvent(new Event('input'));
 reverbEl.value=p&&p.mode!==2?0:(p?.mix??5)/100;
 reverbVal.textContent=Number((100*Number(reverbEl.value)).toFixed(1))+'%';
 reverbEl.disabled=p?.mode===0||p?.mode===1;
 const yaw=meetingYaw(cameraAzimuth);
 await Promise.all([spatialAudio,...peerAudio.values()].map(async graph=>{
  graph.setListenerOrientation(yaw);
  await graph.applyProfile(p)
 }));
 localStorage.setItem('aau930-meeting',name);
 profileMessage.textContent=(p?.name||'Default')+' · '+['Centred','HRTF','HRTF + '+(p?.duration||40)+' ms'][p?.mode??2];
}
function profileError(e){profileMessage.textContent=e.message}
document.getElementById('apply-profile').onclick=()=>setMeetingProfile(profileList.value).catch(profileError);
document.getElementById('profile-import').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 try{
  if(file.size>500000)throw Error('File too large');
  const list=JSON.parse(await file.text());Profiles.add(list);refreshProfiles();
  profileList.value=list[0].name;profileMessage.textContent='Imported. Select and apply.'
 }catch(err){profileError(err)}
};
window.addEventListener('storage',refreshProfiles);
try{
 refreshProfiles();
 const saved=localStorage.getItem('aau930-meeting');
 if(saved&&Profiles.read().some(p=>p.name===saved)){profileList.value=saved;setMeetingProfile(saved).catch(profileError)}
}catch(e){profileError(e)}
