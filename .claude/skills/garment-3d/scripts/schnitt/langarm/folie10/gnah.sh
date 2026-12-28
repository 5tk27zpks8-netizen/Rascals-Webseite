export EXPO=-1.33; B=/opt/tools/bpyenv/bin/python; $B gnah.py -- "a,0,0,.46,8;b,45,0,.46,8;c,90,0,.46,8" >/dev/null 2>&1 & $B gnah.py -- "d,180,0,.46,8;e,0,-.36,-.46,8;f,20,0,.55,45" >/dev/null 2>&1; wait
python3 -I -c "
from PIL import Image
o=Image.new('RGB',(2100,1400))
for i,k in enumerate('abcdef'): o.paste(Image.open('nz_'+k+'.png').convert('RGB'),((i%3)*700,(i//3)*700))
o.save('gn.png')"
