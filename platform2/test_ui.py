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
 p.on('console',lambda m:print(m.text[:200]) if m.type=='error' else None)
 p.add_init_script("""const a=AudioContext.prototype.createBufferSource;AudioContext.prototype.createBufferSource=function(){let s=a.call(this);s.playbackRate.value=14;return s}""")
 def equipment(camera=False):
  if camera:p.evaluate("""window.FaceMesh=class{initialize(){} setOptions(){} onResults(f){this.f=f}send(){let a=Array(468).fill({x:.5});a[33]={x:.3};a[263]={x:.7};this.f({multiFaceLandmarks:[a]})}};void 0""")
  p.click('#ready' if camera else '#demo');p.wait_for_selector('#checks')
  p.click('#left');p.click('#right');p.check('#ears');p.click('#go')
 def fill():
  p.eval_on_selector_all('#equipment select','els=>els.forEach(e=>e.selectedIndex=1)');p.check('#agree');p.click('#consent button')
 def answer():
  p.wait_for_selector('#body form')
  if p.locator('input[name=speaker0]').count():
   assert p.locator('.option .identity').all_text_contents()==['Left · Cat','Centre · Owl','Right · Bear']*2
   assert p.locator('.panel.on').count()==0
  p.eval_on_selector_all('fieldset','els=>els.forEach(e=>e.querySelector("input").click())');p.get_by_text('Continue',exact=True).click()
 def visit():
  p.goto(url+'?src=campus');p.wait_for_function('!!document.querySelector("#equipment select")')
 try:
  visit()
  if os.getenv('PREVIEW'):p.screenshot(path=os.environ['PREVIEW'],full_page=True)
  p.click('#try');equipment();p.wait_for_selector('.panel .identity');p.get_by_text('Sample 2',exact=True).click()
  assert p.locator('.panel .identity').all_text_contents()==['Left · Cat','Centre · Owl','Right · Bear']
  assert p.locator('.panel.on').count()==1
  if os.getenv('FIG'):p.locator('#panels').screenshot(path=os.environ['FIG']+'/panels.png')
  for pos in ['Left · Cat','Right · Bear','Centre · Owl']:
   p.get_by_role('button',name=pos).click()
   assert p.inner_text('.panel.on .identity')==pos
   assert p.locator('.talking:visible').count()==1
   p.wait_for_function("parseFloat(document.querySelector('.panel.on').style.getPropertyValue('--voice'))>0.1")
  p.get_by_role('button',name='Stop',exact=True).click()
  assert p.locator('.panel:visible').count()==3 and p.locator('.talking:visible').count()==0
  assert not fetch('dashboard')['sessions']
  p.goto(url+'admin/');p.fill('#key',admin);p.click('#login button');p.wait_for_selector('#desk')
  p.locator('#gates .buttons').last.locator('button').first.click();p.get_by_text('New invitation').click();p.wait_for_function('document.querySelector("#ticket").value.length>10')
  ticket=p.input_value('#ticket')
  p.click('#copyTicket');p.get_by_text('Copied',exact=True).wait_for()
  assert p.evaluate('navigator.clipboard.readText()')==ticket and ' ' not in ticket
  visit();p.get_by_text('Facilitator invitation').click();p.fill('#ticket',ticket);p.click('#ticketCheck');p.wait_for_selector('#agree');fill();equipment()
  p.get_by_text('Play practice').click();p.get_by_text('Play sample').click();answer()
  p.wait_for_function('document.querySelector("#step").textContent.includes("2 of 3")')
  k=p.text_content('#private');visit();p.get_by_text('Resume or withdraw',exact=True).click();p.fill('#recover',k);p.click('#resume');equipment()
  for i in range(5):p.get_by_text('Play sample').click();answer()
  for i in '123':p.get_by_text('Sample '+i,exact=True).click()
  p.get_by_text('Give preference').click();answer();p.get_by_text('Thank you for listening').wait_for()
  d=fetch('dashboard')['sessions'][0];assert d['status']=='COMPLETED' and len(d['answers'])==7
  fetch('gate',env='remote',enabled=True);visit();p.click('#take');fill();equipment(True);p.wait_for_selector('#private')
  p.get_by_text('Play practice').click()
  for i in range(6):p.get_by_text('Play sample').click();answer()
  for i in '123':p.get_by_text('Sample '+i,exact=True).click()
  p.get_by_text('Give preference').click();answer();p.get_by_text('Thank you for listening').wait_for()
  sessions=fetch('dashboard')['sessions']
  assert len(sessions)==2 and not errors,errors
  p.goto(url+'admin/');p.fill('#key',admin);p.click('#login button');p.wait_for_selector('#desk')
  def download(selector):
   with p.expect_download() as dl:p.click(selector)
   return dl.value.path().read_text(encoding='utf-8-sig')
  rows=list(csv.DictReader(io.StringIO(download('#csv'))))
  assert len(rows)==14 and json.loads(download('#json'))['sessions']==sessions
  assert {s['env'] for s in sessions}=={'remote','development'}
  for s in sessions:
   print(s['code'],s['status'],s['flags'],s['order'],s['topics'])
   assert s['status']=='COMPLETED' and s['source']=='campus'
   group=[r for r in rows if r['code']==s['code']]
   assert len(group)==7 and [json.loads(r['answers']) for r in group]==s['answers']
   assert [r['mode'] for r in group]==list(s['order']*2)+['']
   for j,topic in enumerate(s['topics']):
    assert s['answers'][3+j]['correct']==[0,1,0][topic]
  print('PASS simulated remote session, dashboard, scoring, CSV and JSON')
  print('PASS demo, admin, development, interrupted resume, 7 saved forms, remote simulated calibration')
 except Exception:
  print(errors,p.locator('body').inner_text()[-650:]);raise
 b.close()
srv.shutdown()
