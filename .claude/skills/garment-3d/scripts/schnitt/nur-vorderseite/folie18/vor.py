# Folie 18: Foto (549x702) auf die Arbeitsfläche legen, Kragen, Ausschnitt, Knöpfe und Logo aus dem Stoffbild nehmen, Logo als Abziehbild
import cv2,numpy as np,json
s,tx,ty=1.27,184.4,28.0; json.dump(dict(s=s,tx=tx,ty=ty),open('lage.json','w')); W,H=1088,1024
p=cv2.imread('katalog-original.png',-1)[...,:3].astype(np.float32); h0,w0=p.shape[:2]; BG=np.array([205.,207.,208.])
g=p.max(2); a=g<130; n,l,st,_=cv2.connectedComponentsWithStats(a.astype(np.uint8)); a=l==1+int(np.argmax(st[1:,4])); a=cv2.morphologyEx(a.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
from scipy.ndimage import binary_fill_holes; a=binary_fill_holes(a).astype(np.uint8)
q=np.clip((205-p[...,2])/(205-32),0,1)*(cv2.dilate(a,np.ones((3,3)))>0); q=np.where(cv2.erode(a,np.ones((3,3)))>0,1,q).astype(np.float32)
poly=lambda P,v=1: cv2.fillPoly(np.zeros((h0,w0),np.uint8),[np.round(np.array(P)*16).astype(np.int32)],v,shift=4)
KRAG=[(185,51),(186,72),(191,90),(196,108),(199,123),(210,119),(224,113),(236,107),(248,103),(256,103),(262,101.5),(269,107),(275,114),(281.3,124.5),(290,118.5),(306,106.5),(313,104),(322,107.5),(334,112),(346,117.5),(356,121.5),(367,124.5),(369,108),(371.5,88),(372,60),(370,51),(352,0),(200,0)]   # Kragenblatt mit Ausschnitt
mk=cv2.dilate(poly(KRAG),np.ones((3,3)))
kn=np.zeros((h0,w0),np.uint8); [cv2.circle(kn,c_,6,1,-1) for c_ in ((276,147),(276,186))]
LX0,LY0,LX1,LY1=334,170,410,232; ml=np.zeros((h0,w0),np.uint8); ml[LY0:LY1,LX0:LX1]=1
fl=cv2.erode(((g<95)&(a>0)).astype(np.uint8),np.ones((5,5)),borderValue=0)>0; ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=p[yy,xx]; f=np.where((fl|(cv2.erode((g<95).astype(np.uint8),np.ones((3,3)),borderValue=0)>0)&(a>0))[...,None],p,lut[ix])
# Rumpf-Umriss: über der Schulter steht nur der Kragen, der ein eigenes Teil ist
sch=np.ones((h0,w0),np.float32); X=np.arange(w0); ys=np.interp(X,[0,180,212,337.5,369,548],[0,54,39.5,39.5,54.5,0]); Y_=np.arange(h0)[:,None]; ob=(X>180)&(X<369); sch=np.where(ob[None],np.clip(Y_-ys[None]+.5,0,1),1).astype(np.float32); q2=q*sch
def lege(b,ks=1,inter=cv2.INTER_CUBIC): return cv2.warpAffine(b,np.float32([[s*ks,0,(tx+.5)*ks-.5],[0,s*ks,(ty+.5)*ks-.5]]),(W*ks,H*ks),flags=inter,borderMode=cv2.BORDER_REPLICATE)
glatt=f.copy(); u=cv2.bilateralFilter(f,7,7,2.0); glatt=u+(f-u)*.45      # JPEG-Blöcke zurücknehmen
R=lege(glatt).clip(0,255); A=lege(q2,1,cv2.INTER_LINEAR).clip(0,1); Av=lege(q,1,cv2.INTER_LINEAR).clip(0,1)
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(glatt,2).mean(2).astype(np.float32))
cv2.imwrite('katalog-vorn.png',(lege(f).clip(0,255)*Av[...,None]+110*(1-Av[...,None])).astype(np.uint8)); cv2.imwrite('kragen_foto.png',lege(f,3).clip(0,255)[0:600,1050:2150].astype(np.uint8))
P=np.clip(mk+kn+ml,0,1).astype(np.float32); np.save('printmask_front.npy',lege(P,1,cv2.INTER_LINEAR)); np.save('printmask_back.npy',np.zeros((H,W),np.float32))
# für die Rückseite zusätzlich Knopfleiste und Zugfalten unter dem Kragen herausnehmen
np.save('hals.npy',lege(np.clip(mk+cv2.dilate(poly([(222,100),(330,100),(318,140),(300,150),(298,230),(255,230),(255,150),(238,140)]),np.ones((5,5))),0,1).astype(np.float32),1,cv2.INTER_LINEAR))
T=lambda x,t: x*s+t; J={'front':dict(x0=T(LX0-.5,tx),x1=T(LX1-.5,tx),y0=T(LY0-.5,ty),y1=T(LY1-.5,ty))}
r=p[LY0:LY1,LX0:LX1]; k=12; U=cv2.resize(r,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); cv2.imwrite('logo_roh.png',U.clip(0,255).astype(np.uint8)); json.dump(J,open('decal.json','w')); print(J)
cv2.imwrite('g1.png',(255*(R/255.)**.5).astype(np.uint8))
