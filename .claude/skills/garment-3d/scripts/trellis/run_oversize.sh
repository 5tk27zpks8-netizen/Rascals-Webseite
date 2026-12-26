#!/bin/bash
# Oversize washed (Folie 16): komplette Kette
set -e; cd "$(dirname "$0")"; export GARMENT_WORK=$PWD; export OV_SLOTS=${OV_SLOTS:-"-0.28,-0.065,0.13,0.035,0.05,0.13;0.28,-0.065,0.13,0.035,0.05,0.13"}; export OV_PATCHES=${OV_PATCHES:-"0.28,-0.07,0.26,0.2,-0.98,0.0,0.105;-0.18,0.05,0.47,-0.3,0.0,0.95,0.06"}; export OV_SLEEVE_IT=${OV_SLEEVE_IT:-60} OV_COLLAR_K=${OV_COLLAR_K:-0.5}; B=/opt/tools/bpyenv/bin/python
$B smooth.py 2>&1 | grep -E "sweater.glb|Ärmel|Kragen|Tiefe|Keil|Nacken|Schlitz|eingezogen"; $B patch.py 2>&1 | grep "mit Flicken"
$B proj.py >/dev/null 2>&1; $B geo.py 2>&1 | tail -1; $B bake_ao.py 2>&1 | grep "AO fertig"
python3 -I masks.py >/dev/null; python3 -I flat.py | grep -v verschoben
for sd in front back; do PROJ_NOPRINTFIX=1 PROJ_F0=0.12 PROJ_SUFFIX=_flat python3 -I proj3.py $sd 1.0 | grep "fit iou"; done
python3 -I comp_ov.py
python3 -I print_ov.py /home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png | grep -v Helm
python3 -I decal_json.py . >/dev/null; python3 -I ../h2n.py . ${OV_NRM:-0.15}
GARMENT_SPEC=0 GARMENT_EXPOSURE=-1.7 GARMENT_LIGHT_FOLLOW=1 GARMENT_DECAL_NY=${GARMENT_DECAL_NY:-0.15} $B build.py 2>&1 | grep -E "Decal|Error"
cd .. && python3 -I sheet.py ov/ oversize-washed | tail -1
