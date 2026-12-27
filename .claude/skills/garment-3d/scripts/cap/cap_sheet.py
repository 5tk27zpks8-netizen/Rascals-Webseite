# Bögen für die Cap: Katalogfoto neben gleicher Modellansicht + 8 Winkel
import sys, numpy as np
from PIL import Image, ImageDraw
D=sys.argv[1].rstrip('/')+'/'; KAT=sys.argv[2]; OUT=sys.argv[3]
def trim(im,pad=20):
    a=np.array(im.convert('L')); ys,xs=np.nonzero(a<235)
    return im.crop((max(xs.min()-pad,0),max(ys.min()-pad,0),min(xs.max()+pad,im.width),min(ys.max()+pad,im.height)))
k=Image.open(KAT).convert('RGB'); k=k.crop((0,int(k.height*0.3),k.width,k.height)); k=trim(k,6)
m=trim(Image.open(D+'kat_view.png').convert('RGB'))
H=600; k=k.resize((int(k.width*H/k.height),H),Image.LANCZOS); m=m.resize((int(m.width*H/m.height),H),Image.LANCZOS)
W=Image.new('RGB',(k.width+m.width+60,H+50),'white'); W.paste(k,(20,40)); W.paste(m,(k.width+40,40))
d=ImageDraw.Draw(W); d.text((20,12),'Katalog Folie '+__import__('os').environ.get('CAP_FOLIE','39')+' (Original 161 px)',fill=(0,0,0)); d.text((k.width+40,12),'3D-Modell, gleicher Blickwinkel',fill=(0,0,0))
W.save(OUT+'-vergleich.jpg',quality=92)
tiles=[trim(Image.open(D+f'ang{i}.png').convert('RGB')) for i in range(8)]
th=420; tiles=[t.resize((int(t.width*th/t.height),th),Image.LANCZOS) for t in tiles]; tw=max(t.width for t in tiles)
S=Image.new('RGB',(tw*4+50,th*2+30),'white')
for i,t in enumerate(tiles): S.paste(t,(10+(i%4)*(tw+10)+(tw-t.width)//2,10+(i//4)*(th+10)))
S.save(OUT+'-8-winkel.jpg',quality=92); print('ok',W.size,S.size)
