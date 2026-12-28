# nur Kragen: Grauansicht ohne form.py
. ./env.sh; export GREY=1 SPP=16 EXPO=-1.33 PRE=grey ANGS=${ANGS:-0 1 2 3 4}; python3 polo.py | grep -v Abw; /opt/tools/bpyenv/bin/python bau.py 2>&1 | grep -E "Error|Dreiecke|line "; bash rend.sh
python3 -I - <<'P'
from PIL import Image
o=Image.new('RGB',(2400,1800))
for n,i in enumerate((0,1,2,3,4)): 
    im=Image.open('grey%d.png'%i).convert('RGB'); o.paste(im.crop((220,40,640,355)).resize((800,600),3) if i!=99 else im,((n%3)*800,(n//3)*600))
im=Image.open('grey0.png').convert('RGB'); o.paste(im.resize((514,600)),(1600,600)); o.save('g2.png')
P
