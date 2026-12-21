from app import *
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import threading,logging
logging.getLogger('werkzeug').setLevel(logging.ERROR)
tmp=tempfile.TemporaryDirectory()
root=Path(tmp.name)
build(root/'experiment')
admin=secrets.token_urlsafe(32)
app=make_app(root/'db',admin,root/'experiment','Synthetic run only')
srv=make_server('127.0.0.1',0,app,threaded=True)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/experiment/'
def fetch(op,**kw):
 with app.test_client() as c:return c.post(BASE+'api/'+op,json=kw,headers={'Authorization':'Bearer '+admin}).json
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required'])
 p=b.new_page(permissions=['clipboard-read','clipboard-write']);p.set_default_timeout(6500);errors=[]
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
 p.on('console',lambda m:print(m.text[:200]) if m.type=='error' else None)
 with app.test_client() as c:
  for f in ('chapter.wav','room.html','ir_80ms.wav'):assert c.get(BASE+'admin/tuning/'+f).status_code==403
 p.goto(url);p.click('#theme')
 assert p.locator('html').get_attribute('data-theme')=='dark'
 p.click('a[href="/experiment/tune/"]')
 f=p
 assert 'GUEST' in p.inner_text('#status')
 with app.test_client() as c:
  assert c.get(BASE+'tune/room.html').status_code==404
  assert c.post(BASE+'api/dashboard',json={}).status_code==403
 f.wait_for_function('document.querySelector("audio")?.duration>125')
 f.evaluate('audio.play()')
 f.wait_for_function('audio.currentTime>.3')
 f.evaluate('''window.check=ctx.createAnalyser();outs.forEach(g=>g.connect(check));window.signal=()=>{let x=new Float32Array(2048);check.getFloatTimeDomainData(x);return x.some(v=>Math.abs(v)>.001)}''')
 for i in range(3):
  f.locator('#modes button').nth(i).click();f.wait_for_function('signal()')
 for ms in ['20','40','60','80']:f.select_option('#duration',ms)
 f.click('#save');f.click('#reset');f.click('#load')
 assert f.input_value('#duration')=='80'
 f.fill('#name','Reference');f.click('#reset');f.click('#save');f.select_option('#library','0');f.select_option('#other','1');f.click('#blind');f.click('#two');f.click('#reveal');assert 'Reference' in f.inner_text('#feedback')
 with p.expect_download() as save:f.click('#export')
 assert len(json.loads(save.value.path().read_text()))==2
 f.click('#theme');p.wait_for_function('document.documentElement.dataset.theme==="light"')
 f.click('#theme')
 f.evaluate('''sample(30);if(filtered!==30)throw Error('yaw');by('smooth').value=100;sample(0);if(filtered<=0)throw Error('filter')''')
 if os.getenv('FIG'):
  p.set_viewport_size(dict(width=1260,height=1450))
  f.evaluate('''by('reset').click();by('smooth').value=80;update();last=0;
   for(let i=0;i<144;i++){last=performance.now()-33;sample(25*Math.sin(i/15))}
   by('timing').textContent='Illustration · injected yaw';document.querySelector('details').open=false;''')
  f.locator('main').screenshot(path=os.environ['FIG']+'/tune.png')
 f.click('#camera');f.wait_for_selector('text=Stop camera',timeout=20000)
 f.evaluate('parent.testTrack=stream.getVideoTracks()[0]')
 if os.getenv('SHOT'):p.screenshot(path=os.getenv('SHOT'))
 f.evaluate('shutdown()')
 p.wait_for_function('testTrack.readyState==="ended"')
 f.click('#leave');p.wait_for_url(url)
 assert not errors and not fetch('dashboard')['sessions'],errors
 print('PASS access, narration, rendering, preset, themes, yaw filter, simulated webcam shutdown, no session')
 b.close()
srv.shutdown()
