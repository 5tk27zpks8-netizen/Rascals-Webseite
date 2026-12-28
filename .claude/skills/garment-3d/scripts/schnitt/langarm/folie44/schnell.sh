# schneller Durchlauf: $1 = Prüfordner; FROM=tex überspringt Form und Verschattung
[ "$DRUCK" = 1 ] && python3 -I druck.py 2>/dev/null >/dev/null
. ./env.sh; unset GREY PRE ANGS; G=$T/node_modules/.bin/gltf-transform; [ -x $G ] || G="npx --no-install gltf-transform"; B=/opt/tools/bpyenv/bin/python
[ "$FROM" = tex ] || { python3 naht.py >/dev/null; python3 form.py > form.log; python3 -I rueck.py; python3 form.py > form.log && python3 haube.py >> form.log && GREY=1 SPP=8 $B bau.py 2>&1 | grep -E "Error|line "; $B ao.py 2>&1 | grep -E "Error|AO"; }
[ "$FOTO" = 1 ] && python3 foto.py
python3 textur.py > tex.log && $B bau.py 2>&1 | grep -E "Error|Dreiecke|line "
python3 -I $T/../.claude/skills/garment-3d/scripts/schnitt/glb_browserfest.py tee.glb web0.glb >/dev/null; $G webp web0.glb web1.glb --quality 92 >/dev/null; $G optimize web1.glb web.glb --compress meshopt --texture-compress webp --texture-size 4096 --simplify false >/dev/null
cp web.glb $T/assets-src/trellis/$NAME.web.glb; V=$S/viewer/t_$KEY/g; mkdir -p $V; (cd $S/viewer; NUR=$KEY OUT=$V/rascals-3d-ansicht.html python3 -I bau.py 1.11 0.62 2>/dev/null); cp $S/viewer/shot.js $V/; (cd $V; DSF=4 HASH=\#noaa-ss WARTE=7000 node shot.js $KEY ${W:-0,1,2,4,6}; python3 -I ../../../sh45/halb.py w-$KEY-*.png)
mkdir -p $1; for i in 0 1 2 3 4 5 6 7; do [ -f $V/w-$KEY-$i.png ] && cp $V/w-$KEY-$i.png $1/browser-gross-$i.png; done; cp fv.png $1/katalog.png; cp fh.png $1/katalog-hinten.png; python3 -I ueb.py $1
python3 -I nah.py $1
