# nur Geometrie/Material neu, Textur bleibt: $1 = Prüfordner, W = Winkel
. ./env.sh; unset GREY PRE ANGS; G=$T/node_modules/.bin/gltf-transform; [ -x $G ] || G="npx --no-install gltf-transform"; B=/opt/tools/bpyenv/bin/python
$B bau.py 2>&1 | grep -E "Error|Dreiecke|line "
python3 -I $T/../.claude/skills/garment-3d/scripts/schnitt/glb_browserfest.py tee.glb web0.glb >/dev/null; $G webp web0.glb web1.glb --quality 95 >/dev/null; $G optimize web1.glb web.glb --compress meshopt --texture-compress false --simplify false >/dev/null
cp web.glb $T/assets-src/trellis/$NAME.web.glb; V=$S/viewer/t_$KEY/g; (cd $S/viewer; NUR=$KEY OUT=$V/rascals-3d-ansicht.html python3 -I bau.py 1.11 0.62 2>/dev/null); (cd $V; DSF=4 HASH=\#noaa-ss WARTE=7000 node shot.js $KEY ${W:-0} >/dev/null; python3 -I ../../../sh8/halb.py w-$KEY-*.png)
for i in 0 1 2 3 4 5 6 7; do [ -f $V/w-$KEY-$i.png ] && cp $V/w-$KEY-$i.png $1/browser-gross-$i.png; done
