# Vergleichsbild: Katalogfoto (nur Vorderseite vorhanden) neben Modell von vorn, darunter Rückseite und schräge Ansicht
from PIL import Image; import numpy as np, sys
d=sys.argv[1]
def zu(p,grau=False,H=1000,W=1180):
    i=Image.open(p).convert('RGB'); i=i.crop((60,285,1060,1345)) if grau else i; a=np.array(i).astype(int); a=(a.max(2)<999) if grau else (a.min(2)<200); y=np.where(a.sum(1)>3)[0]; x=np.where(a.sum(0)>3)[0]; c=i.crop((max(x[0]-2,0),max(y[0]-2,0),min(x[-1]+3,i.width),min(y[-1]+3,i.height))); k=min(H/c.height,(W-60)/c.width); c=c.resize((int(c.width*k),int(c.height*k)),3); o=Image.new('RGB',(W,H+100),'white'); o.paste(c,((W-c.width)//2,(H+100-c.height)//2)); return o
o=Image.new('RGB',(2360,2200),'white')
for n,(p,g) in enumerate((('katalog-original.png',True),(d+'/ang0.png',False),(d+'/ang4.png',False),(d+'/ang1.png',False))): o.paste(zu(p,g),((n%2)*1180,(n//2)*1100))
o.save(d+'/polo-aq-vergleich.jpg',quality=93); o.save(d+'/vergleich.png')
