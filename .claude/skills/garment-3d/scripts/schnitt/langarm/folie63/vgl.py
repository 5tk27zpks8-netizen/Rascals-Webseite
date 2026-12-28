# Vergleichsbild: Katalogfoto (nur Rücken) neben dem Modell, darunter die ergänzten Ansichten
from PIL import Image,ImageDraw,ImageFont; import numpy as np, sys
fo=ImageFont.truetype('/home/user/Rascals-Webseite/teamshop-3d/assets-src/fonts/Manrope[wght].ttf',34); fo.set_variation_by_axes([600])
def zu(p,t,H=960,W=1180):
    i=Image.open(p).convert('RGB'); a=np.array(i).min(2)<200; y=np.where(a.sum(1)>3)[0]; x=np.where(a.sum(0)>3)[0]; c=i.crop((x[0]-2,y[0]-2,x[-1]+3,y[-1]+3)); k=min(H/c.height,(W-60)/c.width); c=c.resize((int(c.width*k),int(c.height*k)),3); o=Image.new('RGB',(W,H+140),'white'); o.paste(c,((W-c.width)//2,90+(H-c.height)//2)); ImageDraw.Draw(o).text((40,28),t,font=fo,fill=(20,24,31)); return o
o=Image.new('RGB',(2360,2200),'white')
for n,(p,t) in enumerate((('fh.png','Katalogfoto Folie 63 (nur Rücken)'),('ang4.png','Modell hinten'),('ang0.png','Modell vorn (ergänzt)'),('ang2.png','Modell Seite (ergänzt)'))): o.paste(zu(p,t),((n%2)*1180,(n//2)*1100))
o.save(sys.argv[1],quality=93)
