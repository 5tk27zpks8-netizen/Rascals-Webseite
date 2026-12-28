# Vergleichsbild: Katalogfoto (ohne Kopf beschnitten) neben Modell, vorn und hinten
from PIL import Image; import sys
d=sys.argv[1]; K=Image.open('katalog-original.png').convert('RGB'); o=Image.new('RGB',(2000,2000),'white')
for n,(b,a) in enumerate((((0,196,558,816),0),((560,0,1179,826),4))):
    c=K.crop(b); k=min(940/c.width,960/c.height); c=c.resize((int(c.width*k),int(c.height*k)),3); o.paste(c,((1000-c.width)//2,n*1000+(1000-c.height)//2)); m=Image.open(d+'/ang%d.png'%a).convert('RGB'); k=min(1000/m.width,1000/m.height); m=m.resize((int(m.width*k),int(m.height*k)),3); o.paste(m,(1000+(1000-m.width)//2,n*1000+(1000-m.height)//2))
o.save(d+'/tshirt-helm-vergleich.jpg',quality=93); o.save(d+'/vergleich.png')
