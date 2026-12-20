"""Local integration check with generated audio and no external ICE servers."""
import os,asyncio,sys
from pathlib import Path
from playwright.async_api import async_playwright
from server.signaling import make_handler
import websockets
async def run():
 _,handler=make_handler()
 async with websockets.serve(handler,'127.0.0.1',0) as server,async_playwright() as pw:
  port=server.sockets[0].getsockname()[1]
  b=await pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--allow-loopback-in-peer-connection','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--disable-features=WebRtcHideLocalIpsWithMdns','--mute-audio','--autoplay-policy=no-user-gesture-required'])
  pages=[]
  for i in range(4):
   p=await b.new_page()
   pages.append(p)
   p.on('pageerror',lambda e:print(e));p.on('console',lambda m:print(m.text[:110]) if m.type=='error' else None)
   await p.route('**/*',lambda r:r.fulfill(body='<body></body>',content_type='text/html'))
   await p.goto('http://127.0.0.1:7771/')
   for name in ['spatial-audio','webrtc']:await p.add_script_tag(path='client/'+name+'.js')
   await p.evaluate("""async ([port,i])=>{
    window.ac=new AudioContext({sinkId:{type:'none'}});window.AudioContext=class extends AudioContext{constructor(){super({sinkId:{type:'none'}})}};let dest=ac.createMediaStreamDestination();
    window.osc=ac.createOscillator();osc.frequency.value=330+55*i;osc.connect(dest);osc.start()
    navigator.mediaDevices.getUserMedia=async()=>dest.stream;
    window.client=new WebRTCClient({signalingUrl:'ws://127.0.0.1:'+port,room:'fixture',iceServers:[],localVideoEl:document.createElement('video')});
    window.meters=new Map();
    client.onPeerJoined=()=>document.createElement('video')
    client.onAudioTrack=async(id,t)=>{let g=new SpatialAudio({reverbMix:0});await g.attachTrack(t);g.setSourcePosition(45,0.5);
     let meter=g._ctx.createAnalyser();g._panner.connect(meter);meters.set(id,{meter,g})}
    await client.start()
   }""",[port,i])
   await p.wait_for_timeout(250)
  for p in pages:
   await p.wait_for_function("()=>meters.size===3 && client._peers.size===3 && [...client._peers.values()].every(({pc})=>pc.signalingState==='stable' && pc.remoteDescription && pc.localDescription)",timeout=10000)
  print('PASS: four local browser pages negotiated six connections and built twelve panner graphs. No audio flow inferred.')
  if '--negotiation-only' in sys.argv:
   await b.close()
   return
  await pages[0].wait_for_timeout(2000)
  for p in pages:
   if await p.evaluate("()=>[...client._peers.values()].some(({pc})=>pc.iceGatheringState==='complete' && !pc.localDescription.sdp.includes('a=candidate'))"):
    await b.close()
    print('BLOCKED: ICE gathering completed without a local candidate. Media and disconnect checks unverified.')
    sys.exit(2)
  for i,p in enumerate(pages):
   await p.wait_for_function("""()=>meters.size===3&&[...meters.values()].every(({meter})=>{let v=new Float32Array(2048);meter.getFloatTimeDomainData(v);return v.some(x=>Math.abs(x)>0.001)})""",timeout=12000)
   print(i+1,'received three non-silent panner outputs')
  await pages[-1].evaluate('client.disconnect()')
  for p in pages[:-1]:await p.wait_for_function('()=>client._peers.size===2',timeout=3000)
  print('PASS',b.version,'four tabs, twelve incoming audio paths, disconnect')
  await b.close()
asyncio.run(run())
