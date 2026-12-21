"""Loopback WSGI study service. Expose only /experiment/ through HTTPS."""
import os, time, csv, io, secrets, hashlib, json, sqlite3, tempfile, sys, re
from contextlib import contextmanager
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory, Response, abort
import qrcode
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'pilot'))
from start import build
BASE='/experiment/'
ORDERS=('ABC','ACB','BAC','BCA','CAB','CBA')
SOURCES=('campus','cafe','online','lab','direct','demo')
ENV=('remote','lab','development')
OPEN=('ACTIVE','INTERRUPTED')
KEY=[[2,1],[0,2],[2,1]]
EQUIP={'headphones':['Over-ear','On-ear','In-ear','Earbuds','Other'],
       'connection':['Wired','USB','Bluetooth','Unknown'],
       'screens':['Laptop','Single monitor','Two monitors','Three or more'],
       'noise':['Quiet','Shared room','Office','Public space'],
       'distance':['Under 30 cm','30–40 cm','41–50 cm','Over 50 cm','Unknown']}
seven=list('1234567')
pref=['Sample 1','Sample 2','Sample 3','No preference','None acceptable']
slots=['Left','Centre','Right','Unsure']
forms=[{'location':['Inside head','Near ears','Between me and screen','At screen','Beyond screen','Unsure'],'natural':seven,'stable':seven+['Unsure']},
       {'speaker0':slots,'speaker1':slots,'follow':seven,'distinguish':seven},
       {'natural':pref,'preferred':pref,'use':['Yes','Maybe','No'],'comfort':['Yes','No','Unsure'],'camera':['Yes','Maybe','No']}]
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def require(ok,msg='Invalid request',code=400):
    if not ok:abort(code,description=msg)
def text(v):return v if isinstance(v,str) else ''
def serial(v):return json.dumps(v,sort_keys=True,separators=(',',':'))
def make_app(db,admin,assets,notice='',public='http://127.0.0.1:7380/experiment/'):
    if len(admin)<24:raise ValueError('Admin key must have at least 24 characters')
    if not public.endswith(BASE):raise ValueError('PUBLIC_URL must end in /experiment/')
    pg=str(db).startswith(('postgresql://','postgres://'))
    app=Flask(__name__,static_folder=None)
    app.config['MAX_CONTENT_LENGTH']=16384
    files=Path(assets)
    h=hashlib.sha256(notice.encode())
    for p in [Path(__file__),*sorted((HERE/'web').glob('*')),*sorted(files.rglob('*'))]:
        if p.is_file():h.update(p.name.encode());h.update(p.read_bytes())
    version=h.hexdigest()[:16]
    @contextmanager
    def transaction():
        if pg:
            import psycopg
            con=psycopg.connect(db)
        else:con=sqlite3.connect(db,timeout=20)
        def sql(q,*params):return con.execute(q.replace('?','%s') if pg else q,params)
        try:
            if pg:sql('SELECT pg_advisory_xact_lock(9302602)')
            else:sql('BEGIN IMMEDIATE')
            yield sql
            con.commit()
        except BaseException:
            con.rollback();raise
        finally:con.close()
    with transaction() as sql:
        for table in ('settings','sessions','tickets','reviews'):
            sql(f'CREATE TABLE IF NOT EXISTS avs2_{table} (k TEXT PRIMARY KEY, v TEXT NOT NULL)')
        sql("INSERT INTO avs2_settings VALUES ('state',?) ON CONFLICT DO NOTHING",serial(dict(counts=dict.fromkeys(ENV,0),enabled={},version=version)))
        state=json.loads(sql("SELECT v FROM avs2_settings WHERE k='state'").fetchone()[0])
        if state['version']!=version:
            state.update(enabled={},version=version)
            sql("UPDATE avs2_settings SET v=? WHERE k='state'",serial(state))
    def save(sql,key,r):
        sql('INSERT INTO avs2_sessions VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v',key,serial(r))
    def rows(sql):
        now=time.time();result={}
        for key,v in sql('SELECT k,v FROM avs2_sessions').fetchall():
            r=json.loads(v)
            if r['status'] in OPEN:
                age=now-r['last']
                if age>=86400:r['status']='ABANDONED'
                elif age>=1200:r['status']='INTERRUPTED'
                if r['status']!='ACTIVE':save(sql,key,r)
            result[key]=r
        return result
    def assign(pool,mode,now):
        a=[0]*18
        for r in pool:
            if r['env']==mode and r['version']==version and r['status'] in (*OPEN,'COMPLETED','QUALITY_FLAGGED'):
                a[r['cell']]+=1
        def score(i):return (a[i],sum(a[i%6::6]),sum(a[i//6*6:i//6*6+6]),secrets.randbits(32))
        i=min(range(18),key=score)
        return dict(cell=i,order=ORDERS[i%6],target=i//6,topics=[(j+i//6+i%3)%3 for j in range(3)])
    @app.after_request
    def headers(resp):
        resp.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','Permissions-Policy':'camera=(self), microphone=()'})
        return resp
    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    def err(e):return jsonify(error=e.description),e.code
    @app.get(BASE)
    def home():return send_from_directory(HERE/'web','index.html')
    @app.get(BASE+'tune/')
    def guest():
        html=(HERE/'tuning/room.html').read_text(encoding='utf8')
        return (html.replace('<title>Tuning room', '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Guest tuning room')
            .replace('RESEARCHER PREVIEW','GUEST · PRESETS SAVED IN THIS BROWSER')
            .replace('Close room','Listening room')
            .replace("parent.document.getElementById('studio').close()", "{window.shutdown();location.assign('/experiment/')}")
            .replace('CHAPTER_URL','tune/chapter.wav').replace('LONG_IR_URL','tune/ir_80ms.wav'))
    @app.get(BASE+'tune/chapter.wav')
    def narration():
        return send_from_directory(HERE/'tuning','chapter.wav')
    @app.get(BASE+'tune/ir_80ms.wav')
    def reflection():
        return send_from_directory(HERE.parent/'experiment/app/assets','ir_80ms.wav')
    @app.get(BASE+'admin/')
    def dashboard():return send_from_directory(HERE/'web','admin.html')
    @app.get(BASE+'<path:path>')
    def static(path):
        if path in ('style.css','study.js','entry.js','admin.js','theme.js','profiles.js'):return send_from_directory(HERE/'web',path)
        if path in ('ir.wav','camera-head-tracker.js','landmark-to-yaw.js') or re.fullmatch(r'(sound|model)/[\w.-]+',path):
            return send_from_directory(files,path)
        abort(404)
    @app.get(BASE+'admin/tuning/<name>')
    def tuning(name):
        require(secrets.compare_digest(request.headers.get('Authorization','').encode(),('Bearer '+admin).encode()),'Invalid researcher key',403)
        if name=='ir_80ms.wav':
            return send_from_directory(HERE.parent/'experiment/app/assets',name)
        if name in ('room.html','chapter.wav'):
            return send_from_directory(HERE/'tuning',name)
        abort(404)
    @app.get(BASE+'qr/<src>.png')
    def qr(src):
        require(src in SOURCES)
        buf=io.BytesIO();qrcode.make(public+'?src='+src).save(buf,format='PNG')
        return Response(buf.getvalue(),mimetype='image/png')
    @app.post(BASE+'api/<op>')
    def api(op):
        d=request.get_json();require(isinstance(d,dict))
        now=int(time.time())
        adminop=op in ('dashboard','review','gate','ticket','csv','json')
        if adminop:require(secrets.compare_digest(request.headers.get('Authorization','').encode(),('Bearer '+admin).encode()),'Invalid researcher key',403)
        with transaction() as sql:
            cfg=json.loads(sql("SELECT v FROM avs2_settings WHERE k='state'").fetchone()[0])
            require(cfg['version']==version,'Study updated. Reload the page.',409)
            def config():
                sql("UPDATE avs2_settings SET v=? WHERE k='state'",serial(cfg))
            info=dict(enabled=cfg['enabled'],version=version,notice=notice,equipment=EQUIP)
            if op=='info':return info
            if op=='gate':
                env=d.get('env');enable=d.get('enabled')
                require(env in ENV and type(enable)==bool)
                require(not enable or env=='development' or bool(notice.strip()),'Approved study information must be configured first.',409)
                cfg['enabled'][env]=enable;config()
                sql('INSERT INTO avs2_reviews VALUES (?,?)',secrets.token_hex(16),serial(dict(time=now,env=env,enabled=enable,version=version)))
                return info
            if op=='ticket':
                env=d.get('env');require(env in ('lab','development') and cfg['enabled'].get(env),'Open that environment first.',409)
                token=secrets.token_urlsafe(16)
                sql('INSERT INTO avs2_tickets VALUES (?,?)',digest(token),serial(dict(env=env,expires=now+1800,version=version)))
                return dict(ticket=token)
            if op=='invitation':
                item=sql('SELECT v FROM avs2_tickets WHERE k=?',digest(text(d.get('ticket')))).fetchone()
                require(item,'Invalid or used invitation.',403)
                item=json.loads(item[0])
                require(item['expires']>now and item['version']==version and cfg['enabled'].get(item['env']),'Invitation expired or paused.',403)
                return dict(env=item['env'])
            pool=rows(sql)
            if adminop:
                data=sorted(pool.values(),key=lambda x:x['code'])
                if op=='review':
                    match=[(k,v) for k,v in pool.items() if v['code']==d.get('code')]
                    require(len(match)==1)
                    key,r=match[0];decision=d.get('decision')
                    require((r['status'] in ('COMPLETED','QUALITY_FLAGGED','INVALID','DUPLICATE') and decision in ('INVALID','DUPLICATE','COMPLETED') and (decision!='COMPLETED' or len(r.get('answers',[]))==7)) or (r['status'] in OPEN and decision=='INVALID'),'Cannot review this session.',409)
                    reason=d.get('reason')
                    require(reason in ('technical','duplicate','verified','protocol'))
                    sql('INSERT INTO avs2_reviews VALUES (?,?)',secrets.token_hex(16),serial(dict(code=r['code'],time=now,previous=r['status'],decision=decision,reason=reason)))
                    r['status']=decision;save(sql,key,r);return dict(ok=True)
                if op=='csv':
                    buf=io.StringIO();w=csv.writer(buf)
                    w.writerow('code version env source status order target topics equipment flags trial mode answers'.split())
                    for r in data:
                        for i,a in enumerate(r.get('answers',[]) or [None]):
                            w.writerow([r[k] for k in ('code','version','env','source','status','order','target')]+[serial(r['topics']),serial(r.get('equipment')),serial(r.get('flags')),i if a else '',r['order'][i%3] if a and i<6 else '',serial(a)])
                    return Response(buf.getvalue(),mimetype='text/csv')
                if op=='json':return dict(sessions=data,audit=[json.loads(v) for v, in sql('SELECT v FROM avs2_reviews')])
                return dict(**info,public=public,sessions=data)
            token=text(d.get('token'));require(re.fullmatch('[a-f0-9]{48}',token),'Invalid recovery key',403)
            key=digest(token);r=pool.get(key)
            if op=='withdraw':
                require(r,'Session not found',404)
                r={k:r[k] for k in ('code','version','env','order','target','topics','cell')}
                r.update(status='WITHDRAWN',source='removed',last=now)
                save(sql,key,r);return dict(status='WITHDRAWN')
            if op=='join' and not r:
                require(d.get('version')==version,'Reload before starting.',409)
                ticket=text(d.get('ticket'));env='remote'
                if ticket:
                    item=sql('SELECT v FROM avs2_tickets WHERE k=?',digest(ticket)).fetchone()
                    require(item,'Invalid or used invitation.',403)
                    item=json.loads(item[0]);require(item['expires']>now and item['version']==version,'Invitation expired.',403)
                    env=item['env'];sql('DELETE FROM avs2_tickets WHERE k=?',digest(ticket))
                require(cfg['enabled'].get(env),'Enrolment is paused.',409)
                require(d.get('consent') is True and d.get('checked') is True and (d.get('tracked') is True or env=='development'),'Consent and equipment checks required.')
                eq=d.get('equipment');require(isinstance(eq,dict) and set(eq)==set(EQUIP) and all(eq[k] in vs for k,vs in EQUIP.items()))
                src=d.get('source');require(src in SOURCES)
                cfg['counts'][env]+=1;config()
                code=env[0].upper()+str(cfg['counts'][env]).zfill(4)
                r=dict(code=code,version=version,env=env,source=src,started=now,last=now,status='ACTIVE',equipment=eq,tracked=d.get('tracked') is True,consent=now,flags=[],answers=[],**assign(pool.values(),env,now))
                save(sql,key,r)
            require(r,'Recovery key not found.',404)
            require(r['version']==version,'Session belongs to an earlier study version.',409)
            def view():
                return dict(code=r['code'],env=r['env'],status=r['status'],cell=r['cell'],next=len(r.get('answers',[])),tracked=r.get('tracked'))
            if op=='resume' or op=='join':return view()
            require(op=='answer')
            i=d.get('trial');require(type(i)==int and 0<=i<=6)
            a=d.get('answer');schema=forms[i//3]
            require(isinstance(a,dict) and set(a)==set(schema) and all(a[k] in vs for k,vs in schema.items()),'Incomplete answers.')
            if i<len(r.get('answers',[])):
                require(r['answers'][i]['response']==a,'Already submitted. Resume to continue.',409)
                return view()
            require(r['status'] in OPEN and i==len(r.get('answers',[])),'Trial out of sequence or expired.',409)
            quality=d.get('quality');require(isinstance(quality,dict) and set(quality)=={'lost','audio','hidden','device','windows','rate','frames','gap','layout','invert'})
            require(all(type(quality[k])==int and 0<=quality[k]<=10000000 for k in ('lost','audio','hidden','device','windows','rate','frames','gap','invert')) and quality['layout'] in ('panel','windows'))
            flags=[k for k in ('lost','audio','hidden','device','windows') if quality[k]]
            if r['tracked'] and (quality['frames']==0 or quality['gap']>650):flags.append('tracking')
            if r['status']=='INTERRUPTED':flags.append('interruption')
            if r['answers'] and quality['layout']!=r['answers'][0]['quality']['layout']:flags.append('layout')
            r['flags']=sorted(set(r['flags']+flags))
            row=dict(response=a,quality=quality,time=now)
            if 3<=i<6:row['correct']=sum(a['speaker'+str(j)]==slots[k] for j,k in enumerate(KEY[r['topics'][i-3]]))
            r['answers'].append(row);r['last']=now
            r['status']=('QUALITY_FLAGGED' if r['flags'] else 'COMPLETED') if i==6 else 'ACTIVE'
            save(sql,key,r);return view()
    return app

if __name__=='__main__':
    from waitress import serve
    admin=os.getenv('STUDY_ADMIN')
    db=os.getenv('DATABASE_URL','local-study.sqlite3')
    public=os.getenv('PUBLIC_URL','http://127.0.0.1:7380/experiment/')
    if not admin:
        if not public.startswith('http://127.0.0.1:'):raise SystemExit('Set STUDY_ADMIN for hosting')
        admin=secrets.token_urlsafe(32);print('Local researcher key for this run:',admin,flush=True)
    if not public.startswith('http://127.0.0.1:') and (not public.startswith('https://') or not db.startswith(('postgresql://','postgres://'))):raise SystemExit('Hosting requires HTTPS and PostgreSQL')
    notice=Path(os.environ['NOTICE_FILE']).read_text(encoding='utf8') if os.getenv('NOTICE_FILE') else ''
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp)/'experiment')
        service=make_app(db,admin,Path(tmp)/'experiment',notice,public)
        print(public,public+'admin/',flush=True)
        serve(service,host='127.0.0.1',port=7380,threads=6)
