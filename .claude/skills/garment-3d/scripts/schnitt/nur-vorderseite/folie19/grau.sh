. ./env.sh
export GREY=1 SPP=16 EXPO=-1.33 PRE=grey ANGS=${ANGS:-0 1 2 3 4}; python3 form.py > form.log && python3 polo.py > polo.log && cat polo.log && /opt/tools/bpyenv/bin/python bau.py 2>&1 | grep -E "Error|Dreiecke|line "; bash rend.sh
python3 -I - <<'P'
from PIL import Image
o=Image.new('RGB',(2400,1700))
for n,i in enumerate((0,1,2,3,4)): o.paste(Image.open('grey%d.png'%i).convert('RGB').resize((800,933)).crop((0,70,800,920)),((n%3)*800,(n//3)*850))
o.save('g.png'); h=Image.new('RGB',(2400,1654))
for n,i in enumerate((0,1,2,4)): h.paste(Image.open('grey%d.png'%i).convert('RGB').crop((230,30,610,292)).resize((1200,827),3),((n%2)*1200,(n//2)*827))
h.save('g2.png')
P
