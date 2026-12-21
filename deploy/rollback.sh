#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
root=/srv/listening930
site=/srv/www/es-26-ce-9-930.studentproject.aau.dk
client=$site/webrtc-demo/client
route=$site/conf-https/010-listening930.conf
[[ -d $root/previous ]] || exit 1
if [[ -f $root/previous/active ]]; then
 for f in index.html spatial-audio.js; do
  cp -p "$root/previous/$f" "$client/$f.930restore"
  mv -f "$client/$f.930restore" "$client/$f"
 done
 for f in profiles.js meeting-profiles.js; do
  if cmp -s "$root/release/client/$f" "$client/$f"; then rm -- "$client/$f"; fi
 done
 rm "$root/previous/active"
fi
if [[ -e "$route" ]]; then
 cmp "$root/routes.conf" "$route"
 mv "$route" "$root/previous/disabled.conf"
 apache2ctl configtest && systemctl reload apache2
fi
systemctl disable --now listening930.service
echo 'Previous meeting restored. Listening service disabled. Database retained.'
