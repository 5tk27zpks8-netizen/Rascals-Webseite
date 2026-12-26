#!/bin/bash
# Oversize washed (Folie 16): komplette Kette
set -e; cd "$(dirname "$0")"; export GARMENT_WORK=$PWD; B=/opt/tools/bpyenv/bin/python
$B smooth.py 2>&1 | grep -E "sweater.glb|Ärmel|Kragen"; $B patch.py 2>&1 | grep "mit Flicken"
$B proj.py >/dev/null 2>&1; $B geo.py 2>&1 | tail -1; $B bake_ao.py 2>&1 | grep "AO fertig"
python3 -I masks.py >/dev/null; python3 -I flat.py | grep -v verschoben
for sd in front back; do PROJ_NOPRINTFIX=1 PROJ_F0=0.12 PROJ_SUFFIX=_flat python3 -I proj3.py $sd 1.0 | grep "fit iou"; done
python3 -I comp_ov.py
python3 -I print_ov.py /home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png | grep -v Helm
python3 -I decal_json.py . >/dev/null; python3 -I ../h2n.py . 0.5
GARMENT_SPEC=0 GARMENT_EXPOSURE=-1.7 GARMENT_LIGHT_FOLLOW=1 GARMENT_DECAL_NY=${GARMENT_DECAL_NY:-0.15} $B build.py 2>&1 | grep -E "Decal|Error"
cd .. && python3 -I sheet.py ov/ oversize-washed | tail -1
