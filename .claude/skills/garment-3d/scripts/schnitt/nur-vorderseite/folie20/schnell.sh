# wie fertig.sh, aber ohne die acht großen Einzelbilder: nur Browseransichten nach $1
. ./env.sh; unset GREY PRE ANGS; G=$T/node_modules/.bin/gltf-transform; [ -x $G ] || G="npx --no-install gltf-transform"
python3 form.py > form.log && python3 polo.py > polo.log && cat polo.log && python3 textur.py > tex.log && python3 kragen_tex.py && /opt/tools/bpyenv/bin/python bau.py 2>&1 | grep -E "Error|Dreiecke|line "
python3 -I $T/../.claude/skills/garment-3d/scripts/schnitt/glb_browserfest.py tee.glb web0.glb >/dev/null; $G webp web0.glb web1.glb --quality 95 >/dev/null; $G optimize web1.glb web.glb --compress meshopt --texture-compress false --simplify false >/dev/null
cp web.glb $T/assets-src/trellis/$NAME.web.glb; V=$S/viewer/t_$KEY/g; mkdir -p $V; (cd $S/viewer; NUR=$KEY OUT=$V/rascals-3d-ansicht.html python3 -I bau.py 1.11 0.62 2>/dev/null); cp $S/viewer/shot.js $V/; (cd $V; DSF=2 node shot.js $KEY 0,1,2,4,6) >/dev/null
rm -rf $1; mkdir $1; for i in 0 1 2 4 6; do cp $V/w-$KEY-$i.png $1/browser-gross-$i.png; done; cp katalog-vorn.png $1/katalog.png;  cp katalog-original.png $1/;  python3 -I ueb.py $1
