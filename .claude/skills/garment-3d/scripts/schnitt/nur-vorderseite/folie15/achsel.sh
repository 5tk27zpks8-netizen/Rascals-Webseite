GREY=1 /opt/tools/bpyenv/bin/python achsel.py 2>&1 | grep -iE "error|line |Ecke"; python3 -I -c "
from PIL import Image
o=Image.new('RGB',(2100,1400)); [o.paste(Image.open('kg%d.png'%i).convert('RGB'),((i%3)*700,(i//3)*700)) for i in range(6)]; o.save('n3.png')"
