#!/bin/bash
# Run as the normal project owner inside a clean deployment checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
commit=a94d0e5f2bbcb3678236ae2743708cd23857be8f
host=es-26-ce-9-930.studentproject.aau.dk
site=/srv/www/$host
client=$site/webrtc-demo/client
root=/srv/listening930
route=$site/conf-https/010-listening930.conf
unit=/etc/systemd/system/listening930.service
die(){ echo "Stopped: $*" >&2; exit 1; }
[[ $EUID != 0 ]] || die 'Run as the AAU project user on the project server.'
[[ $(systemctl show webrtc.service --value -p WorkingDirectory) == "$site/webrtc-demo" ]] || die 'Unexpected meeting location'
systemctl is-active --quiet webrtc.service || die 'Meeting service inactive'
git diff --exit-code "$commit" -- client platform2 pilot experiment/app || die 'Source differs from frozen commit'
git diff --exit-code HEAD -- deploy || die 'Installer has local changes'
sudo -v
for prog in python3 git tar curl ss apache2ctl systemctl; do command -v "$prog" >/dev/null || [[ -x /usr/sbin/$prog ]] || die "Missing $prog"; done
sudo apache2ctl configtest
[[ -f $site/conf-https/proxy.conf && ! -e $route ]] || die 'Inspect Apache includes'
[[ -z $(ss -H -ltn 'sport = :7380') ]] || die 'Port 7380 occupied'
[[ ! -e $root && ! -e $unit && ! -e /etc/listening930.env ]] || die 'Existing installation or staging directory. Inspect before reusing.'
if id listen930 >/dev/null 2>&1 || getent group listen930 >/dev/null; then die 'Existing system identity'; fi
pg(){ (cd / && sudo -u postgres psql -X -v ON_ERROR_STOP=1 -Atq "$@"); }
[[ $(pg -c "SHOW port") == 5432 ]] || die 'Check PostgreSQL port'
[[ $(pg -c "SELECT count(*) FROM pg_roles WHERE rolname='listen930'") == 0 ]] || die 'Database role exists or PostgreSQL unavailable'
[[ $(pg -c "SELECT count(*) FROM pg_database WHERE datname='listen930'") == 0 ]] || die 'Database exists or PostgreSQL unavailable'
[[ ! -e $client/profiles.js && ! -e $client/meeting-profiles.js ]] || die 'Profile installation present'
baseline(){
 (cd "$client" && sha256sum --check <<'HASH'
bbf032657cc90bc2be8d1972718e2aac639856306a1c56055de3f66f217e3052  index.html
841b50e40042b4220b4408f59d804783f542f136b14d66353994844f391c810e  spatial-audio.js
HASH
 )
}
baseline
# Finish network downloads before touching any live configuration.
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
python3 -m venv "$scratch/preflight"
"$scratch/preflight/bin/python" -m pip download --only-binary=:all: -q -r platform2/requirements.txt -d "$scratch/wheels"
python3 pilot/start.py --build "$scratch/assets"
git archive "$commit" | tar -xf - -C "$scratch"
python3 deploy/lobby.py "$scratch/client/index.html"
mkdir -p "$scratch/experiment/app/assets/mediapipe"
cp experiment/app/assets/mediapipe/face_mesh.tgz "$scratch/experiment/app/assets/mediapipe/"
sudo useradd --system --user-group --home-dir /nonexistent --shell /usr/sbin/nologin listen930
sudo install -d -m 755 "$root" "$root/release"
sudo install -d -m 700 "$root/previous"
sudo cp -p "$client/index.html" "$client/spatial-audio.js" "$root/previous/"
sudo cp -r "$scratch"/{platform2,pilot,experiment,client} "$root/release/"
sudo chmod -R a+rX,go-w "$root/release"
sudo cp -r "$scratch/wheels" "$root/"
sudo chmod -R a+rX,go-w "$root/wheels"
sudo install -d -m 755 -o listen930 -g listen930 "$root/venv"
(cd / && sudo -u listen930 python3 -m venv "$root/venv")
(cd / && sudo -u listen930 "$root/venv/bin/python" -m pip install --no-cache-dir --no-index --find-links="$root/wheels" -q -r "$root/release/platform2/requirements.txt")
sudo chown -R root:root "$root/venv"
sudo install -m 644 deploy/routes.conf "$root/"
sudo install -m 700 deploy/rollback.sh "$root/"
sudo install -m 644 deploy/listening930.service "$unit"
sudo systemd-analyze verify --recursive-errors=no "$unit"
# A private login and independent DB. Credentials never enter the checkout.
dbkey=$(python3 -c 'import secrets;print(secrets.token_hex(32))')
admin=$(python3 -c 'import secrets;print(secrets.token_hex(32))')
sudo install -m 600 /dev/null /etc/listening930.env
printf 'STUDY_ADMIN=%s\nDATABASE_URL=postgresql://listen930:%s@127.0.0.1:5432/listen930\nPUBLIC_URL=https://%s/experiment/\n' "$admin" "$dbkey" "$host" | sudo tee /etc/listening930.env >/dev/null
pg <<SQL
CREATE ROLE listen930 LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '$dbkey';
CREATE DATABASE listen930 OWNER listen930;
REVOKE ALL ON DATABASE listen930 FROM PUBLIC;
SQL
unset dbkey admin
sudo systemctl daemon-reload
sudo systemctl enable --now listening930.service
sudo python3 deploy/check.py --admin
baseline
echo 'Activating the scoped site include and four client files'
undo(){ trap - ERR; sudo bash "$root/rollback.sh"; }
trap undo ERR
sudo install -m 644 "$root/routes.conf" "$route"
sudo apache2ctl configtest
sudo systemctl reload apache2
probe(){ curl --resolve "$host:443:127.0.0.1" --noproxy '*' -fsS --max-time 12 "https://$host/$1"; }
probe experiment/ | grep -q 'LISTENING ROOM'
test "$(curl --resolve "$host:443:127.0.0.1" --noproxy '*' -sS -o /dev/null -w '%{http_code}' --max-time 12 -X POST "https://$host/experiment/api/dashboard")" = 403
test "$(curl --resolve "$host:443:127.0.0.1" --noproxy '*' -sS -o /dev/null -w '%{http_code}' --max-time 12 "https://$host/experiment/admin/")" = 403
sudo touch "$root/previous/active"
for f in profiles.js meeting-profiles.js spatial-audio.js index.html; do
 sudo install -m 644 "$root/release/client/$f" "$client/$f.930new"
 sudo mv -f "$client/$f.930new" "$client/$f"
done
probe '' | cmp - "$root/release/client/index.html"
probe profiles.js | cmp - "$root/release/client/profiles.js"
systemctl is-active --quiet webrtc.service listening930.service
trap - ERR
echo "Ready for external checks at https://$host/experiment/ . Recruitment paused."
echo "Rollback: sudo bash /srv/listening930/rollback.sh"
