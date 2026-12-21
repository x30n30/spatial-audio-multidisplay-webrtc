"""Reproduce the v1.2 digital bench. Run from platform2 with an output directory argument."""
from pathlib import Path
import tempfile,shutil,csv,os,sys,statistics,math,hashlib,json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
def write(name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
assert (root/'client/profiles.js').read_bytes()==(root/'platform2/web/profiles.js').read_bytes()
clips=json.loads((root/'pilot/sound/lines.json').read_text())
for line in sum(clips,[]):assert hashlib.sha256((root/'pilot/sound'/line['file']).read_bytes()).hexdigest()==line['sha']
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME'))
 p=b.new_page()
 def local(r):
  name=r.request.url.split('/')[-1]
  if not name:return r.fulfill(body='<body></body>',content_type='text/html')
  path=root/('experiment/app/assets' if name.startswith('ir_') else 'pilot/sound')/name
  r.fulfill(path=path)
 p.route('**/*',local);p.goto('http://127.0.0.1:7777/')
 p.add_script_tag(path=str(root/'client/profiles.js'))
 yaw=p.evaluate("""()=>{
 const rows=[];
 for(const test of ['step','jitter','sweep'])for(const tau of [0,40,80,120])for(const threshold of [0,1]){
  let y=0;
  for(let i=0;i<180;i++){
   const t=i/30;
   const x=test==='step'?(i>=30?30:0):test==='jitter'? .8*Math.sin(2*Math.PI*7*t):30*Math.sin(2*Math.PI*.5*t);
   y=Profiles.filter(y,x,i?1000/30:0,tau,threshold);
   rows.push({test,tau,threshold,i,x,y})
  }
 }
 return rows
 }""")
 write('yaw.csv',yaw)
 stats=[]
 for tau in [0,40,80,120]:
  for threshold in [0,1]:
   def subset(test):return [r for r in yaw if r['test']==test and r['tau']==tau and r['threshold']==threshold]
   step=subset('step');j=subset('jitter')[30:];sw=subset('sweep')[60:]
   stats.append(dict(tau=tau,threshold=threshold,t90_ms=round((next(r['i'] for r in step if r['y']>=27)-30)*1000/30,2),final_error=30-step[-1]['y'],jitter_rms=math.sqrt(statistics.mean(r['y']**2 for r in j)),sweep_rmse=math.sqrt(statistics.mean((r['x']-r['y'])**2 for r in sw))))
 write('filters.csv',stats)
 rows=p.evaluate("""async clips=>{
 const decode=new OfflineAudioContext(2,1,44100);
 async function load(url){return decode.decodeAudioData(await (await fetch(url)).arrayBuffer())}
 const irs=[await load('ir_40ms.wav'),await load('ir_80ms.wav')],rows=[];
 for(const scene of [0,2,3,4])for(const line of clips[scene]){
  const buf=await load(line.file);
  for(const slot of (scene?[line.slot]:[0,1,2]))for(const mode of ['A','B','C20','C40','C60','C80']){
   const frames=buf.length+8820,ctx=new OfflineAudioContext(2,frames,44100);
   const s=ctx.createBufferSource();s.buffer=buf;
   if(mode==='A')s.connect(ctx.destination);
   else{
    const p=ctx.createPanner();p.panningModel='HRTF';const a=(slot-1)*Math.PI/4;
    p.positionX.value=.5*Math.sin(a);p.positionZ.value=-.5*Math.cos(a);
    s.connect(p);
    if(mode==='B')p.connect(ctx.destination);
    else{
     const n=Number(mode.slice(1)),con=ctx.createConvolver(),dry=ctx.createGain(),wet=ctx.createGain();
     con.buffer=Profiles.impulse(ctx,irs[n>40?1:0],n);dry.gain.value=.95;wet.gain.value=.05;
     p.connect(dry).connect(ctx.destination);p.connect(con).connect(wet).connect(ctx.destination)
    }
   }
   s.start();const data=await ctx.startRendering();let energy=0,peak=0,over=0;
   for(const c of [0,1])for(const x of data.getChannelData(c)){energy+=x*x;peak=Math.max(peak,Math.abs(x));if(Math.abs(x)>=1)over++}
   rows.push({file:line.file,slot,mode,frames,db:10*Math.log10(energy/(2*frames)),peak,over})
  }
 }
 return rows
 }""",clips)
 assert len(rows)==126
 for r in rows:r['delta']=r['db']-next(a['db'] for a in rows if a['file']==r['file'] and a['slot']==r['slot'] and a['mode']=='A')
 write('neural.csv',rows)
 print(b.version,len(rows),'renders',len(yaw),'yaw rows',max(r['peak'] for r in rows),sum(r['over'] for r in rows))
 for m in ['B','C20','C40','C60','C80']:
  ds=[r['delta'] for r in rows if r['mode']==m and not r['file'].startswith('0-')]
  print(m,min(ds),statistics.mean(ds),max(ds),[round(r['delta'],3) for r in rows if r['mode']==m and r['file'].startswith('0-')])
 b.close()
