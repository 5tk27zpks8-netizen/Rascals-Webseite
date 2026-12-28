. ./env.sh
export GREY=1 SPP=16 EXPO=-1.33 PRE=grey ANGS=${ANGS:-0 1 2 4 5}; python3 form.py > form.log && /opt/tools/bpyenv/bin/python bau.py 2>&1 | grep -E "Error|Dreiecke|line "; bash rend.sh
python3 -I - <<'P'
from PIL import Image
o=Image.new('RGB',(2100,980))
for n,i in enumerate((0,1,2,4,5)): o.paste(Image.open('grey%d.png'%i).convert('RGB').resize((420,490) if 0 else (700,817)).crop((60,0,480+60,817)).resize((420,980*420//540 if 0 else 636)),((n%5)*420,(n//5)*640))
o.crop((0,0,2100,640)).save('g.png')
P
