# Ärmelenden aus Sicht der Browserkamera; $1 = Name
ANGS="0" bash grau.sh >/dev/null 2>&1
EXPO=-1.33 /opt/tools/bpyenv/bin/python gnah.py -- "a,0,.29,-.53,14.6,.22;b,45,.20,-.53,14.6,.26" >/dev/null 2>&1 &
EXPO=-1.33 /opt/tools/bpyenv/bin/python gnah.py -- "c,90,0,-.53,14.6,.26;d,180,.29,-.53,14.6,.22" >/dev/null 2>&1; wait
python3 -I -c "
from PIL import Image
o=Image.new('RGB',(2000,500))
for i,k in enumerate('abcd'): o.paste(Image.open('nz_'+k+'.png').convert('RGB').resize((500,500)),(i*500,0))
o.save('man_$1.png')"
