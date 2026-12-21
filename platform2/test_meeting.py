"""Loopback browser profile test. Generated source and two local receiver graphs, no remote server."""
import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
client=Path(__file__).resolve().parents[1]/'client'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--autoplay-policy=no-user-gesture-required'])
 p=b.new_page();errors=[]
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.route('**/*',lambda r:r.fulfill(path=client/(r.request.url.split('?')[0].split('/')[-1] or 'index.html')) if r.request.url.startswith('http://127.0.0.1:7777/') else r.abort())
 p.add_init_script('window.WebSocket=class{close(){}}')
 p.goto('http://127.0.0.1:7777/')
 assert not errors,errors
 records=[dict(name='Preset '+str(n),notes='',rating=4,mode=mode,place=0,radius=42,duration=n,mix=5.5,smooth=40,jitter=.5,tracking=True,mirror=False) for n,mode in [(20,2),(40,0),(60,1),(80,2)]]
 p.set_input_files('#profile-import',dict(name='presets.json',mimeType='application/json',buffer=json.dumps(records).encode()))
 p.wait_for_function('profileList.options.length===5')
 p.evaluate("""async()=>{
  const ctx=new AudioContext(),osc=ctx.createOscillator(),out=ctx.createMediaStreamDestination();osc.connect(out);osc.start();
  for(const slot of ['left','right']){
   const g=new SpatialAudio();await g.attachTrack(out.stream.getAudioTracks()[0]);peerAudio.set(slot,g);slotAssign[slot]=slot
  }
  for(const [name,i] of [['Preset 20',2],['Preset 40',0],['Preset 60',1],['Preset 80',2],['',2]]){
   await setMeetingProfile(name);
   for(const [slot,g] of peerAudio){
    const c=g._convolver.buffer.duration*1000;
    if(Math.abs(c-(+name.split(' ')[1]||40))>.1||g._direct.gain.value!==Number(i===0)||
       Math.abs(g._wetGain.gain.value-(i===2?(name ? 0.055:.05):0))>.001||
       Math.sign(g._panner.positionX.value)!==(slot==='left'?-1:1))throw Error('profile mismatch '+name)
   }
  }
  await setMeetingProfile('Preset 80');
 }""")
 p.reload();p.wait_for_function('profileList.value==="Preset 80"')
 assert not errors,errors
 print('PASS JSON import, 2 peer graphs, 4 IR lengths, bypass, wet gain, position signs, defaults and reload')
 b.close()
