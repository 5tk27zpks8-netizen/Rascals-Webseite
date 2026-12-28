# Fotos auf die Arbeitsfläche legen, Drucke als hochauflösende Abziehbilder
import cv2,numpy as np,json
from scipy.ndimage import binary_fill_holes
s,tx,ty=0.90,93.35,48.0; json.dump(dict(s=s,tx=tx,ty=ty),open('lage.json','w')); W,H=1088,1024
p=cv2.imread('fv.png').astype(np.float32); g=p.mean(2); a=binary_fill_holes(g<140); n,l,st,_=cv2.connectedComponentsWithStats(a.astype(np.uint8)); a=l==1+int(np.argmax(st[1:,4]))
q=np.clip((255-g)/(255-26),0,1); q=np.where(cv2.erode(a.astype(np.uint8),np.ones((3,3)))>0,1,q)*(cv2.dilate(a.astype(np.uint8),np.ones((5,5)))>0)
fl=cv2.erode(a.astype(np.uint8),np.ones((5,5)))>0; ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=p[yy,xx]; f=np.where(fl[...,None],p,lut[ix])
lx0,ly0,lx1,ly1=542,228,676,310
sp=(f.mean(2)-cv2.medianBlur(f.mean(2).astype(np.uint8),9).astype(np.float32)>9); sp[ly0:ly1,lx0:lx1]=0; sp[:330]=0; sp[840:]=0; sp=cv2.dilate(sp.astype(np.uint8),np.ones((3,3)))>0; med=cv2.medianBlur(f.astype(np.uint8),11).astype(np.float32); f=np.where(sp[...,None],med,f); print('helle Pünktchen entfernt',int(sp.sum()))
M=np.float32([[s,0,tx+.5*s-.5],[0,s,ty+.5*s-.5]]); R=cv2.warpAffine(cv2.GaussianBlur(f,(0,0),.35),M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255); A=cv2.warpAffine(q.astype(np.float32),M,(W,H),flags=cv2.INTER_LINEAR).clip(0,1)
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8))
T=lambda x,t: (x+.5)*s-.5+t; J={}
# --- Logo vorn: weiß, 10-fach, Kanten nachgeschärft
r=p[ly0:ly1,lx0:lx1].mean(2); al=np.clip((r-27)/(250-27),0,1); k=10; L=cv2.resize(al,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); L=cv2.GaussianBlur(L,(0,0),2.2); lok=cv2.GaussianBlur(cv2.dilate(L,np.ones((25,25))),(0,0),8).clip(.35,1); L=np.clip((L/lok-.5)*3.4+.5,0,1)*np.clip(lok*1.25,0,1)
rn=np.random.default_rng(3); no=lambda sh,q_: (lambda z:z/z.std())(cv2.GaussianBlur(rn.normal(0,1,sh).astype(np.float32),(0,0),q_)); C=np.clip(244-2.5*(.6*no(L.shape,1.6)+.4*no(L.shape,5)),225,250)
cv2.imwrite('decal_front.png',np.dstack([C,C,C,L*255]).astype(np.uint8)); J['front']=dict(x0=T(lx0-.5,tx),x1=T(lx1-.5,tx),y0=T(ly0-.5,ty),y1=T(ly1-.5,ty))
P=np.zeros(r.shape,np.float32); P=(al>.08).astype(np.float32); P0=np.zeros(p.shape[:2],np.float32); P0[ly0:ly1,lx0:lx1]=cv2.dilate(P,np.ones((3,3))); np.save('printmask_front.npy',cv2.warpAffine(P0,M,(W,H),flags=cv2.INTER_LINEAR)); np.save('printmask_back.npy',np.zeros((H,W),np.float32))
# --- Motiv hinten: Farben aus dem Rückenfoto, Schwarz im Motiv bleibt Stoff
b=cv2.imread('fh.png').astype(np.float32); X0,Y0,X1,Y1=285,155,700,568; r=b[Y0:Y1,X0:X1]; k=6
bg=np.array([18.,16.,17.],np.float32); R6=cv2.resize(r,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); R6=R6+.9*(R6-cv2.GaussianBlur(R6,(0,0),4.5)); R6=cv2.bilateralFilter(R6.clip(0,255),9,14,3)
m=np.maximum(R6.max(2)-17,0); al=np.clip((m-7)/46,0,1); al=al*al*(3-2*al); C=(R6-bg*(1-al[...,None]))/np.maximum(al[...,None],.12); C=C.clip(0,255)
d=cv2.resize((r.max(2)>40).astype(np.uint8),None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST); al*=cv2.GaussianBlur((cv2.dilate(d,np.ones((19,19)))>0).astype(np.float32),(0,0),3)
cv2.imwrite('decal_back.png',np.dstack([C,al*255]).astype(np.uint8))
# Lage: Rückenfoto (Breite Rumpf 182..793, Kragen 27, Saum 933) auf Vorderfoto-Maß (207..770, 55, 928), gleichmäßig verkleinert
kf=.935; cx,cy=(X0+X1)/2,(Y0+Y1)/2; mx=lambda x: 488.5+(x-487.5)*kf; my=lambda y: 55+(y-27)*(928-55)/(933-27); yc=my(cy); J['back']=dict(x0=T(mx(X0-.5),tx),x1=T(mx(X1-.5),tx),y0=T(yc-(cy-Y0)*kf,ty),y1=T(yc+(Y1-cy)*kf,ty))
json.dump(J,open('decal.json','w')); print(J)
o=np.full(R6.shape,17.,np.float32); o=o*(1-al[...,None])+C*al[...,None]; cv2.imwrite('g1.png',np.hstack([cv2.resize(r,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),cv2.resize(o,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)]).clip(0,255))
u=cv2.resize(p[ly0:ly1,lx0:lx1],None,fx=7,fy=7,interpolation=cv2.INTER_CUBIC); v=cv2.resize(L,(u.shape[1],u.shape[0]),interpolation=cv2.INTER_AREA)[...,None]*220+26; cv2.imwrite('g2.png',np.hstack([u,np.repeat(v,3,2)]).clip(0,255))
