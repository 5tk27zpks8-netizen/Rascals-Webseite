# voller Bau: Form, Verschattung, Textur, Netz, 8 Winkel, Webversion, Browserbilder, Prüfordner $1
set -e; . ./env.sh; unset GREY PRE ANGS; B=/opt/tools/bpyenv/bin/python; G=$T/node_modules/.bin/gltf-transform; [ -x $G ] || G="npx --no-install gltf-transform"
python3 naht.py >/dev/null; python3 form.py > form.log; python3 -I rueck.py; python3 form.py > form.log; python3 haube.py >> form.log; python3 foto.py >/dev/null
GREY=1 SPP=8 $B bau.py 2>&1 | grep -E "Error" || true; $B ao.py 2>&1 | grep AO; python3 textur.py > tex.log; SPP=96 EXPO=${EXPO:--1.33} $B bau.py 2>&1 | grep -E "Error|Dreiecke"
bash rend.sh & R=$!
python3 -I $T/../.claude/skills/garment-3d/scripts/schnitt/glb_browserfest.py tee.glb web0.glb; $G webp web0.glb web1.glb --quality 92 >/dev/null; $G optimize web1.glb web.glb --compress meshopt --texture-compress webp --texture-size 4096 --simplify false | tail -1
cp tee.glb $T/assets-src/trellis/$NAME.glb; cp web.glb $T/assets-src/trellis/$NAME.web.glb; ls -la $T/assets-src/trellis/$NAME*; wait $R
V=$S/viewer/t_$KEY; mkdir -p $V/g; (cd $S/viewer; NUR=$KEY OUT=$V/rascals-3d-ansicht.html python3 -I bau.py 1.11 0.62 2>/dev/null); cp $S/viewer/shot.js $V/; cp $V/rascals-3d-ansicht.html $S/viewer/shot.js $V/g/
(cd $V; DSF=2 HASH=\#noaa node shot.js $KEY 0,1,2,3,4,5,6,7; python3 -I -c "import sys;from PIL import Image
for f in sys.argv[1:]:
  a=Image.open(f).convert(chr(82)+chr(71)+chr(66)); a.resize((840,900),Image.BOX).save(f) if a.size[0]>840 else 0" w-$KEY-?.png); (cd $V/g; DSF=4 HASH=\#noaa-ss WARTE=7000 node shot.js $KEY 0,1,2,4,6; python3 -I ../../../sh45/halb.py w-$KEY-*.png)
rm -rf $1; mkdir $1; for i in 0 1 2 3 4 5 6 7; do cp ang$i.png $1/; cp $V/w-$KEY-$i.png $1/browser-$i.png; done; for i in 0 1 2 4 6; do cp $V/g/w-$KEY-$i.png $1/browser-gross-$i.png; done
cp fv.png $1/katalog.png; cp fh.png $1/katalog-hinten.png; python3 -I vgl.py $1/$NAME-vergleich.jpg; python3 -I - $1 $NAME <<'P'
import sys; from PIL import Image
d,n=sys.argv[1:]; o=Image.new('RGB',(3360,1960),'white')
for i in range(8): o.paste(Image.open('ang%d.png'%i).convert('RGB'),((i%4)*840,(i//4)*980))
o.save(f'{d}/{n}-8-winkel.jpg',quality=92)
P
python3 -I ueb.py $1; python3 -I nah.py $1; echo FERTIG
