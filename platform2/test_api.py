import os,tempfile,concurrent.futures,secrets,sys
from pathlib import Path
from app import *
tmp=tempfile.TemporaryDirectory()
db=tmp.name+'/db'
if '--postgres' in sys.argv:
 import pgserver
 import atexit
 pg=Path(tmp.name)/'pg'
 password=secrets.token_urlsafe(24)
 pw=Path(tmp.name)/'password'
 pw.write_text(password+'\n')
 pgserver.initdb(['-U','postgres','--auth=scram-sha-256','--pwfile='+str(pw),'--no-locale','--encoding=UTF8'],pgdata=pg)
 pw.unlink()
 with (pg/'postgresql.conf').open('a') as f:f.write("\nunix_socket_directories = ''\nport = 55439\nlisten_addresses = '127.0.0.1'\n")
 pgserver.pg_ctl(['-l',str(pg/'log'),'start'],pgdata=pg)
 atexit.register(pgserver.pg_ctl,['-m','fast','stop'],pgdata=pg)
 db='postgresql://postgres:'+password+'@127.0.0.1:55439/postgres'
admin=secrets.token_urlsafe(32)
assets=Path(tmp.name)/'experiment';build(assets)
app=make_app(db,admin,assets,'Test only')
app.testing=True
def call(op,status=200,**kw):
 with app.test_client() as c:
  a=c.post(BASE+'api/'+op,json=kw,headers={'Authorization':'Bearer '+admin})
  assert a.status_code==status,(op,a.status_code,a.data[:200])
  return a.json if a.is_json else a.data
def key():return secrets.token_hex(24)
def join(t,**kw):return call('join',version=v,token=t,consent=True,checked=True,tracked=True,equipment={k:a[0] for k,a in EQUIP.items()},source='campus',**kw)
v=call('info')['version']
assert app.test_client().get(BASE+'api/list-exports').status_code==404
assert app.test_client().get(BASE+'qr/campus.png').data.startswith(b'\x89PNG')
assert app.test_client().get(BASE+'../app.py').status_code==404
assert app.test_client().post(BASE+'api/dashboard',json={}).status_code==403
join(key(),status=409)
for env in ENV:call('gate',env=env,enabled=True)
tickets=[call('ticket',env=e)['ticket'] for e in ENV[1:]]
for x in tickets:
 t=key();a=join(t,ticket=x);assert a['env']!='remote'
 join(key(),ticket=x,status=403)
keys=[key() for _ in range(18)]
with concurrent.futures.ThreadPoolExecutor(8) as pool:
 sessions=list(pool.map(join,keys))
assert len(set(s['code'] for s in sessions))==len(set(s['cell'] for s in sessions))==18
t=keys[0];assert join(t)==sessions[0]
quality=dict(lost=0,audio=0,hidden=0,device=0,windows=0,rate=44100,frames=12,gap=55,layout='panel',invert=0)
def answer(i,status=200):
 return call('answer',status,token=t,trial=i,answer={k:a[0] for k,a in forms[i//3].items()},quality=quality)
answer(2,409);answer(0);assert answer(0)['next']==1
call('gate',env='remote',enabled=False)
join(key(),status=409)
assert call('resume',token=t)['next']==1
for i in range(1,7):r=answer(i)
assert r['status']=='COMPLETED'
t=keys[1];quality['hidden']=1
for i in range(7):r=answer(i)
assert r['status']=='QUALITY_FLAGGED'
call('review',code=r['code'],decision='INVALID',reason='technical')
call('gate',env='remote',enabled=True)
new=join(key());assert new['cell']==r['cell'] and new['code']!=r['code']
call('withdraw',token=t);answer(0,409)
assert 'WITHDRAWN' in str(call('csv')) and t not in str(call('json'))
assert 'answers' not in next(s for s in call('dashboard')['sessions'] if s['code']==r['code'])
k=keys[4];code=sessions[4]['code']
call('review',code=code,decision='INVALID',reason='technical')
call('review',409,code=code,decision='COMPLETED',reason='verified')
assert call('resume',token=k)['status']=='INVALID'
clock=time.time
time.time=lambda:clock()+1300
assert call('resume',token=keys[2])['status']=='INTERRUPTED'
time.time=lambda:clock()+90000
assert call('resume',token=keys[2])['status']=='ABANDONED'
time.time=clock
app=make_app(db,admin,assets,'New information sheet')
assert not call('info')['enabled']
call('resume',409,token=keys[3])
call('withdraw',token=keys[3])
app=make_app(db,admin,assets,'')
call('gate',409,env='remote',enabled=True)
print('PASS: allocation, consent gate, invitations, retries, recovery, flags, review, withdrawal, expiry, export',sys.argv)

