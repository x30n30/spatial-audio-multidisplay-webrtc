#!/bin/bash
set -euo pipefail
d=/srv/listening930/release/platform2
test "$(systemctl show listening930 -p WorkingDirectory --value)" = "${d%/*}"
systemctl is-active --quiet listening930
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 - "$d" "$tmp" <<'PY'
"""Generate guest routes from the frozen AAU release in a staging directory."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
out=Path(sys.argv[2])
def read(name,digest):
    data=(root/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise SystemExit('Version mismatch '+name)
    return data.decode()
app=read('app.py','0447e83c04699ecb213d53550b1a356dd31d7b210463c574aa95e0ba72b1464a')
home=read('web/index.html','c21cc55fa271b40548442a76031ddccb778de2f225c89813eda716214f5944b7')
read('tuning/room.html','92c1cc3414087555a59012a0d419b5814d41a8f40c5d73cdecae6a159836565a')
routes="""    @app.get(BASE+'tune/')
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
"""
mark="    @app.get(BASE+'admin/')"
app=app.replace(mark,routes+mark)
compile(app,'app.py','exec')
(out/'app.py').write_text(app)
(out/'index.html').write_text(home.replace('<button id="take"', '<a href="/experiment/tune/">Guest tuning room</a> <button id="take"'))
PY
cp "$d/app.py" "$tmp/original.py"
cp "$d/web/index.html" "$tmp/original.html"
sudo -v
restore(){
 echo 'Restoring previous Listening Room'
 sudo install -m644 "$tmp/original.py" "$d/app.py"
 sudo install -m644 "$tmp/original.html" "$d/web/index.html"
 sudo systemctl restart listening930
}
trap 'restore; exit 1' ERR INT TERM
sudo install -m644 "$tmp/app.py" "$d/app.py"
sudo install -m644 "$tmp/index.html" "$d/web/index.html"
sudo systemctl restart listening930
host=es-26-ce-9-930.studentproject.aau.dk
probe(){ curl --resolve "$host:443:127.0.0.1" --noproxy '*' -sS --max-time 10 "https://$host/experiment/$1" "${@:2}"; }
for i in {1..15}; do
 if probe tune/ -f -o "$tmp/page" && grep -q 'GUEST' "$tmp/page"; then break; fi
 sleep 1
done
grep -q 'GUEST' "$tmp/page"
probe tune/chapter.wav -f -o "$tmp/audio"
cmp "$tmp/audio" "$d/tuning/chapter.wav"
probe tune/ir_80ms.wav -f -o "$tmp/ir"
cmp "$tmp/ir" "$d/../experiment/app/assets/ir_80ms.wav"
test "$(probe admin/ -o /dev/null -w '%{http_code}')" = 403
probe '' -f -o "$tmp/home"
grep -q 'Guest tuning room' "$tmp/home"
trap - ERR INT TERM
echo "PASS https://$host/experiment/tune/"
