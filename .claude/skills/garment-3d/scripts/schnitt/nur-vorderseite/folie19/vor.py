# Folie 19: Foto (1122x1402) auf die Arbeitsfläche legen, Kragen, Ausschnitt, Knöpfe, Streifen und Logo aus dem Stoffbild nehmen, Logo aus der Vereinsvorlage
import cv2,numpy as np,json
from scipy.ndimage import distance_transform_edt as edt
s,tx,ty=.635,177.9,57.0; json.dump(dict(s=s,tx=tx,ty=ty),open('lage.json','w')); W,H=1088,1024
p=cv2.imread('katalog-original.png',-1)[...,:3].astype(np.float32); h0,w0=p.shape[:2]
a=np.load('maske.npy').astype(np.uint8); b=a.copy(); b[530:600]=cv2.morphologyEx(a[520:610],cv2.MORPH_CLOSE,np.ones((25,1),np.uint8))[10:80]; a=b; a[90:270]=cv2.morphologyEx(a[80:280],cv2.MORPH_CLOSE,np.ones((3,25),np.uint8))[10:190]
g=p.min(2); q=np.clip((246-g)/(246-60),0,1)*(cv2.dilate(a,np.ones((3,3)))>0); q=np.where(cv2.erode(a,np.ones((3,3)))>0,1,q).astype(np.float32)
poly=lambda P,v=1: cv2.fillPoly(np.zeros((h0,w0),np.uint8),[np.round(np.array(P)*16).astype(np.int32)],v,shift=4)
KRAG=[(374,117),(376,157),(382,190),(392,225),(406,264),(432,255),(451,245),(466,231),(476,219),(485,209),(497,209),(510,214),(515,226),(525,249),(537,268),(548,282),(556.5,294),(566,283),(583,257),(601,237),(618,217),(632,205),(641,212),(650,214),(663,225),(677,238),(700,250),(729,260),(738,235),(748,200),(753,167),(755,142),(752,125),(746,114),(700,0),(420,0)]
mk=cv2.dilate(poly(KRAG),np.ones((3,3))); kn=np.zeros((h0,w0),np.uint8); cv2.circle(kn,(567,314),12,1,-1); cv2.circle(kn,(496,231),10,1,-1)
LX0,LY0,LX1,LY1=690.4,348.4,796.3,403.7; ml=np.zeros((h0,w0),np.uint8); ml[342:410,684:802]=1
cu=np.zeros((h0,w0),np.uint8); X=np.arange(w0); ys_=[(a[:,x]>0) for x in range(w0)]
for x in list(range(40,246))+list(range(874,1079)):
    z=np.where(a[:640,x])[0]; z=z[z<600]
    if len(z) and z.max()>560: cu[z.max()-27:z.max()+3,x]=1
fl=(cv2.erode(a,np.ones((5,5)),borderValue=0)>0)&(p.max(2)<110)&(cu==0); ix=edt(~fl,return_distances=False,return_indices=True); f=np.where(((a>0)&(cv2.erode(a,np.ones((3,3)))>0)&(cu==0))[...,None],p,p[ix[0],ix[1]])
sch=np.ones((h0,w0),np.float32); ys=np.interp(X,[0,366,433,687,754,1121],[0,129.5,96,95,126,0]); Y_=np.arange(h0)[:,None]; ob=(X>366)&(X<754); sch=np.where(ob[None],np.clip(Y_-ys[None]+.5,0,1),1).astype(np.float32); q2=q*sch
def lege(b,ks=1):
    if s*ks<1: b=cv2.GaussianBlur(b,(0,0),.45/(s*ks))
    return cv2.warpAffine(b,np.float32([[s*ks,0,(tx+.5*s)*ks-.5],[0,s*ks,(ty+.5*s)*ks-.5]]),(W*ks,H*ks),flags=cv2.INTER_CUBIC if s*ks>=1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
u=cv2.bilateralFilter(f,9,10,3.0); glatt=u+(f-u)*.6
R=lege(glatt).clip(0,255); A=lege(q2).clip(0,1); Av=lege(q).clip(0,1)
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(glatt,2).mean(2).astype(np.float32))
cv2.imwrite('katalog-vorn.png',(lege(p).clip(0,255)*Av[...,None]+110*(1-Av[...,None])).astype(np.uint8)); cv2.imwrite('kragen_foto.png',lege(p,3).clip(0,255)[0:800,1050:2150].astype(np.uint8))
P=np.clip(mk+kn+ml+cu,0,1).astype(np.float32); np.save('printmask_front.npy',lege(P).clip(0,1)); np.save('printmask_back.npy',np.zeros((H,W),np.float32))
np.save('hals.npy',lege(np.clip(mk+cv2.dilate(poly([(440,200),(680,200),(640,280),(606,300),(606,440),(522,440),(522,300),(480,280)]),np.ones((9,9))),0,1).astype(np.float32)).clip(0,1))
# Logo: Vereinsvorlage, weißer Rand so schmal wie im Foto, Maul offen
i=cv2.imread('/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png',-1); i=cv2.copyMakeBorder(i,20,20,20,20,cv2.BORDER_CONSTANT,value=(0,0,0,0)); al=i[...,3]>127; c=i[...,:3].astype(int); weiss=al&(c.min(2)>200)
n,l,st,_=cv2.connectedComponentsWithStats(((~al)|weiss).astype(np.uint8),connectivity=4); koerper=l!=l[2,2]; hs=cv2.cvtColor(i[...,:3],cv2.COLOR_BGR2HSV); rot=al&(c[...,2]>120)&(c[...,1]<70)
o=np.zeros(i.shape[:2]+(3,),np.float32); o[:]=(248,246,245); nav=koerper&~weiss&~rot; o[nav]=(62,38,29); o[rot]=(28,2,188); U=4; o[nav]=(44,24,18)
gr=lambda m: np.clip((cv2.GaussianBlur(cv2.resize(m.astype(np.float32),None,fx=U,fy=U,interpolation=cv2.INTER_CUBIC),(0,0),4.2)-.5)*2.2+.5,0,1)   # Kanten der Vorlage glätten
K=gr(koerper); aus=np.clip(25*U+.5-cv2.distanceTransform((K<.5).astype(np.uint8),2,5),0,1); aus=cv2.GaussianBlur(aus.astype(np.float32),(0,0),3); N_,R_=gr(nav)[...,None],gr(rot)[...,None]; O=np.float32([248,246,245])*(1-np.clip(N_+R_,0,1))+(o[nav][0]*N_+np.float32([28,2,188])*R_)/np.maximum(N_+R_,1)
yy,xx=np.where(aus>.5); x0,x1,y0,y1=xx.min(),xx.max()+1,yy.min(),yy.max()+1; O,aus=O[y0:y1,x0:x1],aus[y0:y1,x0:x1]; print('Logo',O.shape,'Seitenverhältnis',O.shape[1]/O.shape[0],'Foto',(LX1-LX0)/(LY1-LY0))
O=cv2.copyMakeBorder(O,8,8,8,8,cv2.BORDER_REPLICATE); aus=cv2.copyMakeBorder(aus,8,8,8,8,cv2.BORDER_CONSTANT,value=0); m=8/(O.shape[1]-16)*(LX1-LX0); D=cv2.resize(np.dstack([O,aus*255]),(1000,int(1000*O.shape[0]/O.shape[1])),interpolation=cv2.INTER_AREA); cv2.imwrite('decal_front.png',D.clip(0,255).astype(np.uint8))
T=lambda x,t: x*s+t; json.dump({'front':dict(x0=T(LX0-m,tx),x1=T(LX1+m,tx),y0=T(LY0-m,ty),y1=T(LY1+m,ty))},open('decal.json','w'))
v=D[...,:3]*(D[...,3:]/255)+np.array([52,35,32])*(1-D[...,3:]/255); w_=cv2.resize(p[340:412,682:805],(D.shape[1],int(D.shape[1]*72/123)),interpolation=3); cv2.imwrite('w.png',np.vstack([v,w_]).clip(0,255).astype(np.uint8))
# Farbgang messen
m=cv2.erode(a,np.ones((9,9)))>0; m&=(cu==0)&(ml==0)&(mk==0)&(kn==0); gg=cv2.GaussianBlur(p,(0,0),2)[m]; L=gg.mean(1); print('Farbgang'); 
for lo,hi in ((8,14),(14,20),(20,25),(25,30),(30,34),(34,38),(38,42),(42,46),(46,52),(52,60)):
    k=(L>=lo)&(L<hi); print(lo,k.sum(),gg[k].mean(0)[::-1].round(1) if k.sum() else '')
i_=p[150:200,520:620].reshape(-1,3).mean(0)[::-1]; print('innen',i_.round(1),'Steg innen',p[60:95,480:640].reshape(-1,3).mean(0)[::-1].round(1),'Blatt',p[150:190,420:450].reshape(-1,3).mean(0)[::-1].round(1),'Brust',p[450:500,400:700].reshape(-1,3).mean(0)[::-1].round(1))
print('Knopf',p[308:321,560:574].reshape(-1,3).mean(0)[::-1].round(1)); c_=p[552:600,100]; print('Bund',[tuple(x[::-1].astype(int)) for x in c_[::3]])
