#!/bin/bash
# Hoodie-Pipeline komplett (Arbeitsordner = dieses Verzeichnis)
set -e; cd "$(dirname "$0")"; B=/opt/tools/bpyenv/bin/python; export GARMENT_WORK=$PWD
$B smooth.py 2>&1 | grep -E "entfernt|geglättet|Kordel |cords"
HS_ZB=${HS_ZB:-0.265} HS_FLAT=${HS_FLAT:-0.09} HS_WH=${HS_WH:-0.21} HS_RISE=${HS_RISE:-0.06} HS_D=${HS_D:-0.075} $B hoodsculpt.py 2>&1 | grep Kapuzenbeutel
$B proj.py 2>&1 | grep -iE "error|verts" || true
$B geo.py 2>&1 | tail -1; $B bake_ao.py 2>&1 | grep "AO fertig"
for sd in front back; do python3 -I proj3.py $sd 1.0 | grep "fit iou"; done
python3 -I print_front.py | tail -1; python3 -I print_back.py "/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png" | tail -1
python3 -I decal_json.py .; python3 -I comp_hoodie.py | tail -1; python3 -I ../h2n.py . 1.6
$B build.py 2>&1 | grep -E "Decal|Kordeln|Error"
cd .. && python3 -I sheet.py hd/ hoodie-navy-college
