# Folie 21: kleines Katalogbild (294x344) vierfach vergrößern, Hintergrund und dunklen Umriss abtrennen, auf die Arbeitsfläche legen (2,4 px je Bildpixel).
# front.png ist wie bei Folie 53 kontrastverstärkt (G); textur.py nimmt das am Ende zurück. Koordinaten E: Bildpixel, Kante der ersten Spalte = 0.
import cv2,numpy as np,json
from PIL import Image
from scipy.ndimage import binary_fill_holes,label,gaussian_filter
S_,tx,ty=2.4,186.8,66.0; G,M0,M1=4.5,238.,60.; W,H=1088,1024; Z=4
a=np.array(Image.open('../alle/21_9.png').convert('RGB')).astype(np.float32); g=a.mean(-1)
gz=cv2.resize(g,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC); pad=cv2.copyMakeBorder(gz,12,12,12,12,cv2.BORDER_CONSTANT,value=206.67)
l,_=label(np.abs(cv2.GaussianBlur(pad,(0,0),1.2)-206.67)<9); hg=l==l[0,0]; m=binary_fill_holes(~hg)
n,l2,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8)); m=(l2==1+int(np.argmax(st[1:,4])))
m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(15,15))); d=cv2.distanceTransform(m,2,5); m=cv2.GaussianBlur((d>3.2).astype(np.float32),(0,0),4)>.5; m=m[12:-12,12:-12]
fl=cv2.distanceTransform(np.pad(m,1).astype(np.uint8),2,5)[1:-1,1:-1]; fl=fl>np.where(np.arange(fl.shape[0])[:,None]>333*4,15,np.where(np.arange(fl.shape[0])[:,None]<14*4,8,10.5))   # dunkler Umriss liegt im Bild: nur Pixel weiter innen zählen
ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros(ix.max()+1,np.float32); lut[ix[yy,xx]]=gz[yy,xx]; f=np.where(fl,gz,lut[ix]); f=f*fl+cv2.GaussianBlur(f,(0,0),3)*(~fl)
lx0,ly0,lx1,ly1=80,75.5,122,101; P=np.zeros(gz.shape,np.float32); P[int(ly0*Z):int(ly1*Z),int(lx0*Z):int(lx1*Z)]=1
# JPEG-Blöcke in ruhigen Flächen glätten, Kanten bleiben
f=cv2.GaussianBlur(cv2.bilateralFilter(f.astype(np.float32),13,6,5),(0,0),2.4)
E=M1*np.power(np.maximum(f,1)/M0,G); s=S_/Z
def lege(q,ks=1): return cv2.warpAffine(q,np.float32([[s*ks,0,(tx+.5*s)*ks-.5],[0,s*ks,(ty+.5*s)*ks-.5]]),(W*ks,H*ks),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
R=lege(E).clip(0,255)[...,None].repeat(3,2); A=lege(cv2.GaussianBlur(m.astype(np.float32),(0,0),1.)).clip(0,1); A[:int(ty)]=0; A[int(ty+344*S_):]=0
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(E,2).astype(np.float32))
K=lege(gz).clip(0,255); cv2.imwrite('katalog-vorn.png',(K*A+110*(1-A)).astype(np.uint8)[...,None].repeat(3,2))
np.save('printmask_front.npy',lege(P).clip(0,1)); np.save('printmask_back.npy',np.zeros((H,W),np.float32)); json.dump(dict(s=S_,tx=tx,ty=ty,G=G,weiss=M0),open('lage.json','w'))
q=f[fl]; print('Stoff p5,25,50,75,95',np.percentile(q,[5,25,50,75,95]))
cv2.imwrite('fvm.png',m.astype(np.uint8)*255)
# Vergleichsfoto fürs Auge: freigestellt, vierfach
cv2.imwrite('fv.png',np.clip(gz*m+255*(1-m),0,255).astype(np.uint8)[...,None].repeat(3,2))
b=cv2.resize(np.clip(gz,0,255).astype(np.uint8),None,fx=1,fy=1)[...,None].repeat(3,2).copy(); c,_=cv2.findContours(m.astype(np.uint8),0,1); cv2.drawContours(b,c,-1,(0,0,255),1); cv2.imwrite('kont.png',b); cv2.imwrite('fk.png',np.clip(R,0,255))
# Logo: gleiches Motiv wie Folie 53 (dort viel größer abgebildet), Lage und Größe aus diesem Foto
q=cv2.imread('../sh53/decal_front.png',-1); yy,xx=np.where(q[...,3]>60); x0,x1,y0,y1=xx.min(),xx.max()+1,yy.min(),yy.max()+1; cv2.imwrite('decal_front.png',q)
BX=(81.6,120.4,76.7,98.9); kx=(BX[1]-BX[0])/(x1-x0); ky=(BX[3]-BX[2])/(y1-y0); print('Logo Maßstab x/y',kx/ky)
X0_,Y0_=BX[0]-x0*kx,BX[2]-y0*ky; T=lambda v,t: v*S_+t-.5
json.dump(dict(front=dict(x0=T(X0_,tx),x1=T(X0_+q.shape[1]*kx,tx),y0=T(Y0_,ty),y1=T(Y0_+q.shape[0]*ky,ty))),open('decal.json','w'))
