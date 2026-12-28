# Folie 53: weißes Foto auf die Arbeitsfläche legen. front.png ist kontrastverstärkt (G) um einen dunklen Mittelwert, damit alle an dunklen Shirts
# erprobten Werte gelten; textur.py nimmt die Verstärkung am Ende zurück. Logo als eigenes Abziehbild.
import cv2,numpy as np,json
from scipy.ndimage import binary_fill_holes
s,tx,ty=0.66,148.6,55.0; G,M0,M1=4.5,233.,60.; json.dump(dict(s=s,tx=tx,ty=ty,G=G,weiss=M0),open('lage.json','w')); W,H=1088,1024
p=cv2.imread('fv.png').astype(np.float32); g=p.mean(2); a=binary_fill_holes(p.min(2)>110); n,l,st,_=cv2.connectedComponentsWithStats(a.astype(np.uint8)); a=l==1+int(np.argmax(st[1:,4]))
fl=cv2.erode(a.astype(np.uint8),np.ones((5,5)))>0; ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=p[yy,xx]; f=np.where(fl[...,None],p,lut[ix])
lx0,ly0,lx1,ly1=338,303,502,402; P=np.zeros(g.shape,np.float32); P[ly0:ly1,lx0:lx1]=1
E=np.repeat((M1*np.power(np.maximum(f.mean(2),1)/M0,G))[...,None],3,2)
def lege(q,ks=1,inter=cv2.INTER_AREA):   # Verkleinern ohne Flimmern: vorher weichzeichnen
    M=np.float32([[s*ks,0,(tx+.5*s-.5+.5)*ks-.5],[0,s*ks,(ty+.5*s-.5+.5)*ks-.5]]); q=cv2.GaussianBlur(q,(0,0),.42) if ks==1 else q
    return cv2.warpAffine(q,M,(W*ks,H*ks),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
R=lege(E).clip(0,255); A=cv2.GaussianBlur(a.astype(np.float32),(0,0),.6); M=np.float32([[s,0,tx+.5*s-.5],[0,s,ty+.5*s-.5]]); A=cv2.warpAffine(A,M,(W,H),flags=cv2.INTER_LINEAR).clip(0,1)
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(E,2)[...,0].astype(np.float32))
K=lege(f).clip(0,255); cv2.imwrite('katalog-vorn.png',(K*A[...,None]+110*(1-A[...,None])).astype(np.uint8))
np.save('printmask_front.npy',cv2.warpAffine(P,M,(W,H),flags=cv2.INTER_LINEAR)); np.save('printmask_back.npy',np.zeros((H,W),np.float32))
T=lambda x,t: (x+.5)*s-.5+t; J={}
# Logo: Schwarz und Grau als Deckung, das hellere Weiß im Helm als zarte zweite Farbe
r=g[ly0:ly1,lx0:lx1]; k=10; U=cv2.resize(r,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); U=U+1.1*(U-cv2.GaussianBlur(U,(0,0),6)); U=cv2.bilateralFilter(U.clip(0,255).astype(np.float32),9,22,4)
sw=np.clip((r<205).astype(np.uint8),0,1); nah=cv2.resize(cv2.GaussianBlur(cv2.dilate(sw,np.ones((3,3))).astype(np.float32),(0,0),.7),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC).clip(0,1); inn=cv2.resize(binary_fill_holes(cv2.morphologyEx(sw,cv2.MORPH_CLOSE,np.ones((5,5)))).astype(np.float32),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC).clip(0,1)
al=np.clip((228-U)/(228-20),0,1)*np.maximum(nah,inn); we=.55*np.clip((U-236)/12,0,1)*inn; A_=np.maximum(al,we); C=np.where(al>=we,10,252).astype(np.float32); C=cv2.GaussianBlur(C,(0,0),.6)
cv2.imwrite('decal_front.png',np.dstack([C,C,C,A_*255]).clip(0,255).astype(np.uint8)); J['front']=dict(x0=T(lx0-.5,tx),x1=T(lx1-.5,tx),y0=T(ly0-.5,ty),y1=T(ly1-.5,ty)); json.dump(J,open('decal.json','w')); print(J)
o=236*(1-A_)+C*A_; cv2.imwrite('g2.png',np.hstack([cv2.resize(r,None,fx=7,fy=7,interpolation=cv2.INTER_CUBIC),cv2.resize(o,None,fx=.7,fy=.7,interpolation=cv2.INTER_AREA)]).clip(0,255))
