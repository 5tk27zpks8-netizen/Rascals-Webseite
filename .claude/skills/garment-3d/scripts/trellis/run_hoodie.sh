#!/bin/bash
# Hoodie-Pipeline komplett (Arbeitsordner = dieses Verzeichnis). FROM=shell überspringt smooth.py (sweater_sm.glb vorhanden).
set -e; cd "$(dirname "$0")"; B=/opt/tools/bpyenv/bin/python; set -o pipefail; export GARMENT_WORK=$PWD
if [ "$FROM" != shell ] && [ "$FROM" != tex ]; then $B smooth.py 2>&1 | grep -E "entfernt|geglättet|Kordel |cords"; cp sweater.glb sweater_sm.glb; fi
if [ "$FROM" != tex ]; then
cp sweater_sm.glb sweater.glb; $B hoodshell.py 2>&1 | grep Kapuze; python3 -I -c "import ast; [ast.parse(open(f).read()) for f in ('hoodshell.py','bodytrim.py','comp_hoodie.py','build.py','print_front.py')]" || { echo SYNTAX; exit 1; }; python3 -I folds.py; $B bodytrim.py 2>&1 | grep -E 'Band|Kordel|fertig|Error'
date +"t0 %T"; $B proj.py 2>&1 | grep -iE "error" || true
$B geo.py 2>&1 | tail -1 & $B bake_ao.py 2>&1 | grep "AO fertig" & 
for sd in front back; do FIT_ONLY=1 python3 -I proj3.py $sd 1.0 | grep "fit iou" & done; wait
date +"t1 %T"; python3 -I print_front.py | tail -1; python3 -I print_back.py "/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png" | tail -1
python3 -I decal_json.py .
fi
date +"t2 %T"; python3 -I katshade.py; python3 -I comp_hoodie.py | tail -1; python3 -I ../h2n.py . 1.6
GARMENT_BLEND=1 $B build.py 2>&1 | grep -E "Decal|Kordeln|Error"
date +"t3 %T"; P=$(( $(nproc)/2 )); [ $P -lt 1 ] && P=1
echo ${ANGS:-0 1 2 3 4 5 6 7} | tr ' ' '\n' | xargs -P $P -I{} sh -c "$B rend.py -- $PWD/ {} >/dev/null 2>&1"
cd .. && python3 -I sheet.py hd/ hoodie-navy-college
