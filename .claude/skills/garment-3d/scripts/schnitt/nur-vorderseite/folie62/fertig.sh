# voller Bau, Webversion, Browserbilder, Prüfordner $1 (NAME = Produkt, KEY = Schlüssel der Ansicht)
set -e; S=/tmp/claude-0/s/711765397658/scratchpad; T=/home/user/Rascals-Webseite/teamshop-3d; W=$(pwd); NAME=${NAME:-washed-tshirt}; KEY=${KEY:-washed}
SPP=${SPP:-96} EXPO=-1.33 bash lauf.sh; python3 blatt.py 0,1,2,3,4,5,6,7; python3 sicht.py
python3 -I $T/../.claude/skills/garment-3d/scripts/schnitt/glb_browserfest.py tee.glb web0.glb; G=$T/node_modules/.bin/gltf-transform; [ -x $G ] || G="npx --no-install gltf-transform"
$G webp web0.glb web1.glb --quality 95 >/dev/null; $G optimize web1.glb web.glb --compress meshopt --texture-compress false --simplify false | tail -1
cp tee.glb $T/assets-src/trellis/$NAME.glb; cp web.glb $T/assets-src/trellis/$NAME.web.glb; ls -la $T/assets-src/trellis/$NAME*
V=$S/viewer/t_$KEY; mkdir -p $V/g; (cd $S/viewer; NUR=$KEY OUT=$V/rascals-3d-ansicht.html python3 -I bau.py 1.11 0.62 2>/dev/null); cp $S/viewer/shot.js $V/; cp $V/rascals-3d-ansicht.html $S/viewer/shot.js $V/g/
(cd $V; node shot.js $KEY 0,1,2,3,4,5,6,7); (cd $V/g; DSF=2 node shot.js $KEY 0,1,2,4,6)
rm -rf $1; mkdir $1; for i in 0 1 2 3 4 5 6 7; do cp ang$i.png $1/; cp $V/w-$KEY-$i.png $1/browser-$i.png; done; for i in 0 1 2 4 6; do cp $V/g/w-$KEY-$i.png $1/browser-gross-$i.png; done
cp katalog-vorn.png $1/katalog.png; cp katalog-hinten.png $1/; cp katalog-original.png $1/; cp v.png $1/vergleich.png; python3 -I - $1 $NAME <<'P'
import sys; from PIL import Image
d,n=sys.argv[1:]; o=Image.new('RGB',(3360,1960),'white')
for i in range(8): o.paste(Image.open('ang%d.png'%i).convert('RGB'),((i%4)*840,(i//4)*980))
o.save(f'{d}/{n}-8-winkel.jpg',quality=92); Image.open('v.png').save(f'{d}/{n}-vergleich.jpg',quality=93)
P
