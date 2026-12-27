# Vergleichsbild: Katalogfoto neben Modell, vorn und hinten, gleich groß
from PIL import Image; import numpy as np, sys
def zu(p,H=1000,W=1180):
    i=Image.open(p).convert('RGB'); a=np.array(i).min(2)<200; y=np.where(a.sum(1)>3)[0]; x=np.where(a.sum(0)>3)[0]; c=i.crop((x[0]-2,y[0]-2,x[-1]+3,y[-1]+3)); k=min(H/c.height,(W-60)/c.width); c=c.resize((int(c.width*k),int(c.height*k)),3); o=Image.new('RGB',(W,H+100),'white'); o.paste(c,((W-c.width)//2,(H+100-c.height)//2)); return o
o=Image.new('RGB',(2360,2200),'white')
for n,p in enumerate(('fv.png','ang0.png','fh.png','ang4.png')): o.paste(zu(p) if n!=2 else Image.open(p).resize((1180,1111)).crop((0,5,1180,1105)),((n%2)*1180,(n//2)*1100))
o.save(sys.argv[1],quality=93)
