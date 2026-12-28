export EXPO=-1.33; B=/opt/tools/bpyenv/bin/python; $B gnah.py -- "a,60,0,.445,20,.13;b,90,0.01,.445,20,.13" >/dev/null 2>&1 & $B gnah.py -- "c,-90,0,.445,20,.13;d,140,0,.45,20,.16" >/dev/null 2>&1; wait
python3 -I -c "
from PIL import Image
o=Image.new('RGB',(2800,700))
for i,k in enumerate('abcd'): o.paste(Image.open('nz_'+k+'.png').convert('RGB'),(i*700,0))
o.save('gz.png')"
