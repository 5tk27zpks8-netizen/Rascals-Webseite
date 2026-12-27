# Folie 14: kleines Helmlogo weiß auf schwarz. Aufbau wie im Foto: Flügel, Ohrkanten, Schweif, Gitter weiß; Außenkontur nicht gedruckt.
import numpy as np, cv2, json
MO='/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/'
m=cv2.imread(MO+'helm-logo-sw.png',-1); a=m[...,3]>127; w=(m[...,:3].min(2)>127)&a; H,W=a.shape
n,l,s,_=cv2.connectedComponentsWithStats(w.astype(np.uint8)); T=lambda ids: np.isin(l,ids)
fl,git,bog,klein=T([2]),T([4]),T([12]),T([3,5,6,7,8,9,14])
# Ohren und Schweif: Lichtflächen der farbigen Fassung desselben Logos, auf die SW-Fassung gelegt
f=cv2.imread(MO+'helm-logo-navy-sand.png',-1); fa=f[...,3]>127; sx,sy=W/f.shape[1],H/f.shape[0]
ga=lambda q: cv2.GaussianBlur(q.astype(np.float32),(0,0),4)
sand=(f[...,2]>200)&(f[...,1]>190)&fa; M=np.float32([[1/sx,0,0],[0,1/sy,0]]); cc,M=cv2.findTransformECC(ga(w),ga(sand),M,cv2.MOTION_AFFINE,(3,300,1e-7),None,5); print('Fassungen Deckung',round(cc,3))
fb=f[...,:3].astype(np.float32); blau=(fb[...,0]>95)&(fb[...,2]<120)&fa&~sand; bl=cv2.warpAffine((blau*255).astype(np.uint8),M,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)>127
bl&=~cv2.dilate(w.astype(np.uint8),np.ones((5,5))).astype(bool); bl=cv2.morphologyEx(bl.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))>0
yy,xx=np.mgrid[0:H,0:W]; ohr=bl&(xx>880)&(yy<420); cv2.imwrite('t_blau.png',np.dstack([w*160,bl*255,ohr*255]).astype(np.uint8))
np.savez('teile.npz',fl=fl,git=git,bog=bog,klein=klein,ohr=ohr,bl=bl,l=l)
# Schweif: im Foto weiß gefüllt mit Kerbe
inn=~w&a; pol=np.array([(120,630),(420,618),(585,604),(474,672),(401,725),(432,757),(387,800),(330,830),(120,690)],np.int32); sch=np.zeros((H,W),np.uint8); cv2.fillPoly(sch,[pol],1); sch=(sch>0)&inn&(yy<cv2.GaussianBlur(np.full((H,W),900,np.float32),(0,0),1)); 
n2,l2,s2,_=cv2.connectedComponentsWithStats(sch.astype(np.uint8)); sch=l2==1+int(np.argmax(s2[1:,4]))
# feine Kontur um Flügel und Gitter (im Foto als dünne graue Linie)
dst=lambda q: cv2.distanceTransform((~q).astype(np.uint8),2,5)
from scipy.ndimage import binary_fill_holes as bfh; d1,d2=dst(fl),dst(bfh(git)); ohr&=d1>12; head=(xx>0.98*yy*0+470)&(yy>250+0*xx)
k1=(d1>23)&(d1<33)&~(((xx>470)&(yy>170+0*xx)&(yy>160))|((yy>600)))&(xx<960); k2=(d2>25)&(d2<35)&(yy>720)&(xx<1500)&inn
A=np.zeros((H,W),np.float32)
for q,v in ((fl,1),(git,.92),(bog,.85),(ohr,1),(sch,1),(klein,.30),(k1,.42),(k2,.38)): A=np.maximum(A,q*v)
A=np.where((l==3),0.55,A).astype(np.float32); A=cv2.GaussianBlur(A,(0,0),1.6)
# Lage: Affine Foto(Ausschnitt 108,118) -> Motiv, mit dem fertigen Motiv nachgezogen
p=cv2.imread('../k14_5.png')[...,:3].astype(np.float32).min(2); x0,y0=108,118; ct=np.clip((p[y0:162,x0:184]-24)/215,0,1); B=np.load('logoB.npy'); sc=B[0,0]
cc,B=cv2.findTransformECC(ct,cv2.GaussianBlur(A,(0,0),sc*.45),B,cv2.MOTION_AFFINE,(3,500,1e-8),None,1); print('Deckung Foto',round(cc,4),B.round(3).tolist())
J=json.load(open('lage.json')); s=J['s']; toW=lambda x,t: (x+.5)*s-.5+t      # Fotopixel -> Arbeitsfläche
X0,Y0=toW(x0,J['tx']),toW(y0,J['ty']); X1,Y1=toW(x0+76,J['tx']),toW(y0+44,J['ty']); Z=1500/(X1-X0); DW,DH=1500,int(round((Y1-Y0)*Z))
M=np.float32([[1/(Z*s),0,0],[0,1/(Z*s),0]]); C=np.c_[B[:,:2]@M[:,:2],B[:,2]].astype(np.float32); al=cv2.warpAffine(A,C,(DW,DH),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP).clip(0,1)
# matter Flachdruck: Gewebe scheint minimal durch
r=np.random.default_rng(3); q=sum(v*(lambda z:z/z.std())(cv2.GaussianBlur(r.normal(0,1,al.shape).astype(np.float32),(0,0),k)) for k,v in ((1.6,.6),(5,.4))); c=np.clip(243-3*q,225,250)
cv2.imwrite('decal_front.png',np.dstack([c,c,c,al*255]).astype(np.uint8)); json.dump(dict(front=dict(x0=X0,x1=X1,y0=Y0,y1=Y1)),open('decal.json','w'))
P=np.zeros((1024,1088),np.float32); Mw=np.float32([[1/s,0,(-J['tx']+.5)/s-.5-x0],[0,1/s,(-J['ty']+.5)/s-.5-y0]]); CW=np.c_[B[:,:2]@Mw[:,:2],B[:,:2]@Mw[:,2]+B[:,2]].astype(np.float32); vo=cv2.GaussianBlur((cv2.dilate(w.astype(np.uint8),np.ones((15,15)))|(A>.1)).astype(np.float32),(0,0),8); P=cv2.warpAffine(vo,CW,(1088,1024),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); np.save('printmask_front.npy',P); np.save('printmask_back.npy',P*0)
v=cv2.resize(al,(76,44),interpolation=cv2.INTER_AREA); v=cv2.GaussianBlur(v,(0,0),.45); u=lambda q: cv2.resize(q,None,fx=13,fy=13,interpolation=cv2.INTER_CUBIC); cv2.imwrite('b.png',(np.vstack([np.hstack([u(ct),u(v)]),np.hstack([u(np.abs(ct-v)),cv2.resize(al,(76*13,44*13),interpolation=cv2.INTER_AREA)])]).clip(0,1)*255).astype(np.uint8))
