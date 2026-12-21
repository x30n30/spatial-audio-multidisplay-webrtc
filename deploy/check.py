"""Local service smoke test. Never log the key, cookies or session records."""
import json,urllib.request as u,sys,time
from pathlib import Path
url='http://127.0.0.1:7380/experiment/'
def post(path,auth=False):
 headers={'Content-Type':'application/json'}
 if auth:
  env=dict(line.split('=',1) for line in Path('/etc/listening930.env').read_text().splitlines())
  headers['Authorization']='Bearer '+env['STUDY_ADMIN']
 return json.load(u.urlopen(u.Request(url+'api/'+path,data=b'{}',headers=headers),timeout=5))
for i in range(30):
 try:
  info=post('info');break
 except OSError:
  if i==29:raise
  time.sleep(1)
assert not info['enabled'].get('remote') and not info['enabled'].get('lab') and not info['notice']
assert b'LISTENING ROOM' in u.urlopen(url).read()
assert b'Tuning room' in u.urlopen(url+'admin/').read()
assert u.urlopen(url+'model/face_mesh.js').status==200
assert u.urlopen(url+'sound/0-0.wav').read(4)==b'RIFF'
if '--admin' in sys.argv:
 assert post('dashboard',True)['version']==info['version']
print('Ready on loopback. Research enrolment closed. Version',info['version'])
