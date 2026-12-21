"""Synthetic browser checks for researcher summaries. No database or live sessions."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
web=Path(__file__).parent/'web'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME'))
 p=b.new_page()
 p.route('http://localhost/experiment/**',lambda r:r.fulfill(path=web/('admin.html' if r.request.url.endswith('/') else r.request.url.split('/')[-1])))
 p.goto('http://localhost/experiment/admin/')
 p.evaluate("""async()=>{
 const responses=[
 {location:'At screen',stable:'Unsure',natural:'7'},
 {location:'Inside head',stable:'2',natural:'1'},
 {location:'Near ears',stable:'5',natural:'3'},
 ...[2,0,1].map(correct=>({correct,follow:'6',distinguish:'3'})),
 {preferred:'Sample 2',natural:'No preference',use:'Yes',camera:'Maybe',comfort:'No'}];
 const base={code:'R0001',env:'remote',version:'now',source:'online',target:0,order:'CAB',status:'COMPLETED',answers:responses.map(response=>({response,correct:response.correct}))};
 api=async()=>({version:'now',enabled:{},sessions:[base,{...base,status:'QUALITY_FLAGGED',code:'R0002'},{...base,env:'development',code:'D0001'},{...base,version:'old',order:'ABC',code:'R0000'}]});
 await refresh()
 }""")
 if os.getenv('FIG'):
  p.evaluate('''document.querySelector('#results').insertAdjacentHTML('afterbegin','<strong>Synthetic example · Remote · Test data only</strong>')''')
  p.locator('#results').screenshot(path=os.environ['FIG']+'/results.png')
 def counts(index):return p.locator('#results > .charts').first.locator('section').nth(index).locator('strong').all_text_contents()
 assert p.locator('.stats strong').all_text_contents()==['2','0','1','1']
 assert counts(0)==['1 / 1','0 / 1','0 / 1','0 / 1','0 / 1']
 assert counts(1)[3]=='1 / 1'
 assert counts(2)==['0 / 2','1 / 2','2 / 2']
 assert counts(3)==['0 / 1','0 / 1','1 / 1']
 p.click('#results summary')
 assert 'Stability · — (n = 0)' in p.inner_text('#results')
 for width in [375,1280]:
  p.set_viewport_size(dict(width=width,height=860))
  assert p.evaluate("document.querySelector('#results').scrollWidth<=document.querySelector('#results').clientWidth")
 p.select_option('#build','old')
 assert counts(0)[1]=='1 / 1'
 p.select_option('#build','now');p.select_option('#env','development')
 assert p.locator('.warning').is_visible()
 p.select_option('#env','lab')
 assert 'No completed sessions' in p.inner_text('#results')
 b.close()
 print('PASS dashboard filtering, review exclusions, order mapping, uncertainty, layouts')
