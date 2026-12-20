"""Build only public pilot resources, then optionally serve on loopback."""
import sys,shutil,tempfile,webbrowser,threading,hashlib,tarfile,urllib.request,functools
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
src=Path(__file__).resolve().parent
assets=src.parent/'experiment/app/assets'
def build(dest):
    dest.mkdir(parents=True,exist_ok=True)
    for f in ('index.html','study.js','style.css'):
        shutil.copyfile(src/f,dest/f)
    shutil.copytree(src/'sound',dest/'sound')
    for f in ('landmark-to-yaw.js','camera-head-tracker.js'):
        data=(assets.parent/'js'/f).read_text(encoding='utf8')
        (dest/f).write_text(data.replace('/assets/mediapipe/', './model/'),encoding='utf8')
    shutil.copyfile(assets/'ir_40ms.wav',dest/'ir.wav')
    tgz=assets/'mediapipe/face_mesh.tgz'
    if not tgz.exists():
        print('Downloading the FaceMesh bundle for local use...')
        tgz.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen('https://registry.npmjs.org/@mediapipe/face_mesh/-/face_mesh-0.4.1633559619.tgz',timeout=90) as r:
            data=r.read()
    else:data=tgz.read_bytes()
    if hashlib.sha256(data).hexdigest()!='a65c9a7509560f29e574c026dc6a667d2154617eb3ba0c287db02350de0c116f':
        raise ValueError('Unexpected FaceMesh archive. Check the cached model.')
    if not tgz.exists():tgz.write_bytes(data)
    (dest/'model').mkdir()
    with tarfile.open(tgz,'r:gz') as ar:
        for item in ar:
            name=Path(item.name).name
            if item.isfile() and item.name=='package/'+name and (name.startswith('face_mesh') or name.startswith('LICENSE')):
                (dest/'model'/name).write_bytes(ar.extractfile(item).read())
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--build':
        build(Path(sys.argv[2])/'experiment')
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp)/'experiment')
            handler=functools.partial(SimpleHTTPRequestHandler,directory=tmp)
            with ThreadingHTTPServer(('127.0.0.1',7377),handler) as http:
                url='http://127.0.0.1:7377/experiment/'
                print(url,'   Ctrl+C to stop')
                threading.Timer(.5,webbrowser.open,args=[url]).start()
                try:http.serve_forever()
                except KeyboardInterrupt:pass
