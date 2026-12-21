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
 p=b.new_page();p.set_default_timeout(6500);errors=[]
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.on('console',lambda m:print(m.text[:200]) if m.type=='error' else None)
 p.add_init_script("""const a=AudioContext.prototype.createBufferSource;AudioContext.prototype.createBufferSource=function(){let s=a.call(this);s.playbackRate.value=14;return s}""")
 def equipment(camera=False):
  if camera:p.evaluate("""window.FaceMesh=class{initialize(){} setOptions(){} onResults(f){this.f=f}send(){let a=Array(468).fill({x:.5});a[33]={x:.3};a[263]={x:.7};this.f({multiFaceLandmarks:[a]})}};void 0""")
  p.click('#ready' if camera else '#demo');p.wait_for_selector('#checks')
  p.click('#left');p.click('#right');p.check('#ears');p.click('#go')
 def fill():
  p.eval_on_selector_all('#equipment select','els=>els.forEach(e=>e.selectedIndex=1)');p.check('#agree');p.click('#consent button')
 def answer():
  p.wait_for_selector('#body form');p.eval_on_selector_all('fieldset','els=>els.forEach(e=>e.querySelector("input").click())');p.get_by_text('Continue',exact=True).click()
 def visit():
  p.goto(url+'?src=campus');p.wait_for_function('!!document.querySelector("#equipment select")')
 try:
  visit()
  if os.getenv('PREVIEW'):p.screenshot(path=os.environ['PREVIEW'],full_page=True)
  p.click('#try');equipment();p.get_by_text('Sample 2',exact=True).click()
  assert not fetch('dashboard')['sessions']
  p.goto(url+'admin/');p.fill('#key',admin);p.click('#login button');p.wait_for_selector('#desk')
  p.locator('#gates .buttons').last.locator('button').first.click();p.get_by_text('New invitation').click();p.wait_for_function('document.querySelector("#ticket").textContent.length>10')
  ticket=p.inner_text('#ticket').split()[-1]
  visit();p.get_by_text('Facilitator invitation').click();p.fill('#ticket',ticket);p.click('#ticketCheck');p.wait_for_selector('#agree');fill();equipment()
  p.get_by_text('Play practice').click();p.get_by_text('Play sample').click();answer()
  p.wait_for_function('document.querySelector("#step").textContent.includes("2 of 3")')
  k=p.text_content('#private');visit();p.get_by_text('Resume or withdraw',exact=True).click();p.fill('#recover',k);p.click('#resume');equipment()
  for i in range(5):p.get_by_text('Play sample').click();answer()
  for i in '123':p.get_by_text('Sample '+i,exact=True).click()
  p.get_by_text('Give preference').click();answer();p.get_by_text('Thank you for listening').wait_for()
  d=fetch('dashboard')['sessions'][0];assert d['status']=='COMPLETED' and len(d['answers'])==7
  fetch('gate',env='remote',enabled=True);visit();p.click('#take');fill();equipment(True);p.wait_for_selector('#private')
  assert len(fetch('dashboard')['sessions'])==2 and not errors,errors
  print('PASS demo, admin, development, interrupted resume, 7 saved forms, remote simulated calibration')
 except Exception:
  print(errors,p.locator('body').inner_text()[-650:]);raise
 b.close()
srv.shutdown()
