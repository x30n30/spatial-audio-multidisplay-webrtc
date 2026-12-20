from playwright.sync_api import sync_playwright
import json,os,threading,functools,tempfile
from pathlib import Path
from start import build
tmp=tempfile.TemporaryDirectory()
build(Path(tmp.name)/'experiment')
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',7379),functools.partial(Quiet,directory=tmp.name))
threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required'])
 for track in (False,True):
  p=b.new_page();p.set_default_timeout(7000)
  errors=[];p.on('pageerror',lambda e: errors.append(e));p.on('console',lambda m:print(m.text[:180]) if m.type=='error' else None)
  p.goto('http://127.0.0.1:7379/experiment/')
  p.evaluate("""()=>{const a=AudioContext.prototype.createBufferSource;AudioContext.prototype.createBufferSource=function(){let s=a.call(this);s.playbackRate.value=14;return s};window.FaceMesh=class{initialize(){} setOptions(){} onResults(f){this.f=f}send(){let a=Array(468).fill({x:.5});a[33]={x:.3};a[263]={x:.7};this.f({multiFaceLandmarks:[a]})}}}""")
  p.click('#ready' if track else '#demo');p.wait_for_selector('#checks')
  p.click('#left');p.click('#right');p.check('#ears');p.click('#go')
  p.get_by_text('Play practice').click()
  for i in range(6):
   p.get_by_text('Play sample').click();p.wait_for_selector('form')
   p.eval_on_selector_all('fieldset','els=>els.forEach(e=>e.querySelector("input").click())');p.get_by_text('Continue').click()
  for i in '123':p.get_by_text('Sample '+i,exact=True).click()
  p.get_by_text('Replay',exact=True).click();p.get_by_text('Give preference').click()
  p.eval_on_selector_all('fieldset','els=>els.forEach(e=>e.querySelector("input").click())');p.get_by_text('Continue').click()
  for ext in ['JSON','CSV']:
   with p.expect_download() as dl:p.get_by_text('Download '+ext).click()
   data=dl.value.path().read_text()
   if ext=='JSON': assert len(json.loads(data)['answers'])==7
   else:assert len(data.splitlines())==8
  assert not errors,errors
  print('passed',track,flush=True);p.close()
 b.close()

s.shutdown()
s.server_close()
tmp.cleanup()
