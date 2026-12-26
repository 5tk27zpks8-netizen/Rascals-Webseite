#!/bin/bash
# Oversize washed (Folie 16): komplette Kette
set -e; cd "$(dirname "$0")"; export GARMENT_WORK=$PWD; export OV_SLOTS=${OV_SLOTS:-"-0.28,-0.065,0.13,0.035,0.05,0.13;0.28,-0.065,0.13,0.035,0.05,0.13"}; export OV_PATCHES=${OV_PATCHES:-"0.28,-0.07,0.26,0.2,-0.98,0.0,0.105;-0.172,0.04,0.475,-0.3,-0.1,0.95,0.03;-0.222,0.035,0.453,-0.5,-0.1,0.86,0.032"}; export OV_LOCALFIX=${OV_LOCALFIX:-""} OV_PATCH_SINK=${OV_PATCH_SINK:-0.004} OV_COLLAR_ZONE=${OV_COLLAR_ZONE:-0.07} OV_SLEEVE_IT=${OV_SLEEVE_IT:-100} OV_RIDGE_IT=${OV_RIDGE_IT:-15} OV_COLLAR_K=${OV_COLLAR_K:-0.45}; B=/opt/tools/bpyenv/bin/python
$B smooth.py 2>&1 | grep -E "sweater.glb|Ärmel|Kragen|Tiefe|Keil|Nacken|Schlitz|eingezogen"; $B localfix.py 2>&1 | grep Lokal || true; $B patch.py 2>&1 | grep "mit Flicken"
$B proj.py >/dev/null 2>&1; $B geo.py 2>&1 | tail -1; $B bake_ao.py 2>&1 | grep "AO fertig"
python3 -I masks.py >/dev/null; python3 -I flat.py | grep -v verschoben
for sd in front back; do PROJ_NOPRINTFIX=1 PROJ_F0=0.12 PROJ_SUFFIX=_flat python3 -I proj3.py $sd 1.0 | grep "fit iou"; done
python3 -I comp_ov.py
python3 -I print_ov.py /home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png | grep -v Helm
python3 -I decal_json.py . >/dev/null; python3 -I ../h2n.py . ${OV_NRM:-0.08}
GARMENT_SPEC=0 GARMENT_EXPOSURE=-1.7 GARMENT_LIGHT_FOLLOW=1 GARMENT_DECAL_NY=${GARMENT_DECAL_NY:-0.15} $B build.py 2>&1 | grep -E "Decal|Error"
cd .. && python3 -I sheet.py ov/ oversize-washed | tail -1
