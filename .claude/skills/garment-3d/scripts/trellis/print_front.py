# Hoodie vorn: weiße Buchstaben + gleichmäßige rote Kontur (Twill-Stil), aus dem Katalogfoto rekonstruiert
import numpy as np, cv2, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from vectorize import smooth_fill
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; M=8
rgb=np.array(Image.open(D+'front.png').convert('RGB')).astype(np.float32)/255.; pm=np.load(D+'printmask_front.npy')
hsv=cv2.cvtColor((rgb*255).astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)
white=(pm>0.5)&(hsv[...,2]>170)&(hsv[...,1]<70)
# Kordel vor dem ersten S (Spalten ~484-504): weiße Fläche horizontal schließen
band=np.zeros_like(white); band[285:445,478:510]=True
cl=cv2.morphologyEx(white.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((1,35),np.uint8))>0
white=white|(band&cl)
white=white|(band&(cv2.morphologyEx(white.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0))
white=cv2.morphologyEx(white.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8))>0
n,l,st,_=cv2.connectedComponentsWithStats(white.astype(np.uint8)); keep=np.isin(l,[i for i in range(1,n) if st[i,4]>=40]); white&=keep
# Konturbreite: Abstand der Druckpixel (ohne Weiß) zur weißen Fläche
dt=cv2.distanceTransform((~white).astype(np.uint8),cv2.DIST_L2,5)
ring=(pm>0.5)&~white&(dt<8)
w=1.8  # Katalog-Nahaufnahme: dünne Kante, ~0,6 der gemessenen (Chroma-Unschärfe verbreitert); print('Konturbreite px (1024er)',round(w,2))
ring2=(pm>0.5)&~white&(dt<6); sat=hsv[...,1]*(hsv[...,2]>60); red_px=rgb[ring2]; ss_=sat[ring2]; r_=rgb[pm>0.5]; rr_=r_[:,0]-(r_[:,1]+r_[:,2])/2; RED=r_[rr_>=np.percentile(rr_,99.5)].mean(0)
# dünne Kontur verliert im JPEG (Chroma halbe Auflösung) Sättigung: Vereinsrot aus der vollflächigen Helmfarbe desselben Fotos
_b=np.array(Image.open(D+'back.png').convert('RGB')).astype(np.float32)/255.; _r=_b[np.load(D+'printmask_back.npy')>0.5]; _rr=_r[:,0]-(_r[:,1]+_r[:,2])/2
RED=_r[_rr>=np.percentile(_rr,80)].mean(0)
WHITE=np.percentile(rgb[cv2.erode(white.astype(np.uint8),np.ones((3,3),np.uint8))>0],70,axis=0)
WHITE=np.full(3,WHITE.mean())  # Rosastich kommt vom Rot-Übersprechen im JPEG: neutral bei gemessener Helligkeit
print('Weiß',(WHITE*255).round(),'Rot',(RED*255).round())
yy,xx=np.where(white); x0,x1,y0,y1=xx.min()-10,xx.max()+11,yy.min()-10,yy.max()+11
crop=white[y0:y1,x0:x1].astype(np.float32)
big=cv2.GaussianBlur(cv2.resize(crop,(crop.shape[1]*M,crop.shape[0]*M),interpolation=cv2.INTER_CUBIC),(0,0),M*0.4)
fill=smooth_fill(big>0.5,M,2.6)
# Blockschrift: Konturen auf gerade Segmente ziehen (Douglas-Peucker), Ecken danach leicht runden
EPS=float(os.environ.get('PF_EPS','0.5'))
cs,hi=cv2.findContours((fill>0.5).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
SS=4; canv=np.zeros((fill.shape[0]*SS//2,fill.shape[1]*SS//2),np.uint8)
ap=[(cv2.approxPolyDP(c,EPS*M,True).astype(np.float32)*SS/2).round().astype(np.int32) for c in cs]
for i,c in enumerate(ap):
    cv2.drawContours(canv,ap,i,255 if hi[0][i][3]<0 else 0,-1,cv2.LINE_8,hi,0)
fill=cv2.resize(canv.astype(np.float32)/255.,(fill.shape[1],fill.shape[0]),interpolation=cv2.INTER_AREA)
fill=np.clip((cv2.GaussianBlur(fill,(0,0),M*0.35)-0.5)*2.2+0.5,0,1)
print('Konturen',len(cs),'Punkte',sum(len(c) for c in ap))
# Kontur = gleichmäßiger Versatz der Füllung
dtb=cv2.distanceTransform((fill<0.5).astype(np.uint8),cv2.DIST_L2,5)
outl=np.clip(w*M+0.5-dtb,0,1)
alpha=np.maximum(fill,outl)
col=RED[None,None]*(1-fill[...,None])+WHITE[None,None]*fill[...,None]
rgba=np.dstack([col/1.2,alpha])  # Albedo-Skala wie Stoff-Komposit
Image.fromarray((np.clip(rgba,0,1)*255).round().astype(np.uint8),'RGBA').save(D+'decal_front.png')
np.save(D+'printbox_front.npy',np.array([x0,x1,y0,y1]))
print('Decal',rgba.shape,'Box',x0,x1,y0,y1)
