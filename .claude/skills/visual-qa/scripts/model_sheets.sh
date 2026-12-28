#!/usr/bin/env bash
# 8-Winkel-Bögen für Produkte: Aufnahme in der Modellprüfung + Katalogbild daneben -> docs/modelle/<id>.png
# Aufruf aus teamshop-3d/ (Dev-Server muss laufen): bash ../.claude/skills/visual-qa/scripts/model_sheets.sh URL KATALOG_EXPORT id ...
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
URL=$1; KAT=$2; shift 2
FR=${FRAMES_DIR:-.qa-frames}
mkdir -p docs/modelle "$FR"
node "$HERE/capture_turntable.mjs" "$URL" "$FR" "$@"
rc=$?
for id in "$@"; do
  [ -f "$FR/$id/w315.png" ] || { echo "$id: keine Aufnahme"; continue; }
  img=$(python3 -c "
import json,sys
k=json.load(open('scripts/katalog/kuratiert.json'))['produkte']
p=next(x for x in k if x['id']=='$id')
import glob
c=sorted(glob.glob('$KAT/img/s%02d_*'%p['slide']))
print(c[p.get('bild',0)] if c else '')")
  name=$(python3 -c "import json;print(next(p['name'] for p in json.load(open('src/data/products.json')) if p['id']=='$id'))")
  python3 "$HERE/sheet.py" "$FR/$id" "$img" "docs/modelle/$id.png" "$name ($id) – 8 Winkel à 45°$( [ -f "$FR/$id/u000.png" ] && echo " + Untersicht")"
done
exit $rc
