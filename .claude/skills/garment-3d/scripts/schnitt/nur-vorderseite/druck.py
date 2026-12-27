# Druck: Motivteile einzeln ins Foto einpassen (Affine über ECC), Decal in Fotolage, Druckmaske
import numpy as np, cv2, json, sys
O=cv2.imread('front.png'); g=O.min(2).astype(np.float32); m=cv2.imread(sys.argv[1],-1).astype(np.float32); al=m[...,3]/255; H,W=al.shape
TL={'RASCALS':(336,742,238,404),'helm':(441,629,356,510),'20':(372,428,438,488),'23':(641,696,438,488),'balken':(397,682,520,564)}

_g=m[...,:3].mean(-1); _c=cv2.morphologyEx(_g,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(9,9))); dn=((_c-_g)>12).astype(np.uint8); nn,ll,ss_,_=cv2.connectedComponentsWithStats(dn,connectivity=8); fl=np.where((ss_[:,4]<34)&(ss_[:,2]<12)&(ss_[:,3]<12))[0]; pk=np.isin(ll,fl[fl>0])&(al>0.5); pk=cv2.dilate(pk.astype(np.uint8),np.ones((3,3)))>0; m[...,:3]=np.where(pk[...,None],cv2.medianBlur(_c.astype(np.uint8),9)[...,None],m[...,:3]); print('Punkte entfernt',int(pk.sum()))
rg=np.random.default_rng(3); wo=sum(a_*(lambda q: q/q.std())(cv2.GaussianBlur(rg.normal(0,1,al.shape).astype(np.float32),(0,0),s_)) for s_,a_ in ((0.8,.62),(2.2,.30),(22,.08))); m[...,:3]*=(0.918-0.024*np.clip(wo,-1.5,3))[...,None]
n,l,st,ce=cv2.connectedComponentsWithStats((al>0.35).astype(np.uint8)); T={}; bx=TL.pop('RASCALS'); R=[i for i in range(1,n) if st[i][1]<330 and st[i][4]>9000]; r0=min(st[i][0] for i in R); r1=max(st[i][0]+st[i][2] for i in R); q0=min(st[i][1] for i in R); q1=max(st[i][1]+st[i][3] for i in R)
for o,i in enumerate(sorted(R,key=lambda i: ce[i][0])):   # jeder Buchstabe einzeln
    f=lambda v,a,b,c,d: c+(v-a)/(b-a)*(d-c); k='B%d'%o; x,y,w,h=st[i][:4]; T[k]=(l==i).astype(np.uint8); TL[k]=(f(x,r0,r1,bx[0]+2,bx[1]-2)-2,f(x+w,r0,r1,bx[0]+2,bx[1]-2)+2,f(y,q0,q1,bx[2]+2,bx[3]-2)-2,f(y+h,q0,q1,bx[2]+2,bx[3]-2)+2)
for k in ('helm','20','23','balken'): T[k]=np.zeros((H,W),np.uint8)
for i in range(1,n):
    if i in R: continue
    x,y=ce[i]; T['balken' if y>862 else '20' if x<262 and y>560 else '23' if x>918 and y>560 else 'helm'][l==i]=1
X0,X1,Y0,Y1=330,748,232,570; Z=4.4; DW,DH=int((X1-X0)*Z),int((Y1-Y0)*Z); D=np.zeros((DH,DW,4),np.float32); P=np.zeros(g.shape,np.float32)
for k,(x0,x1,y0,y1) in TL.items():
    a=al*cv2.dilate(T[k],np.ones((5,5))); L=m[...,:3].mean(-1)*a+32*(1-a); ys,xs=np.where(T[k]); u0,u1,v0,v1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; e=2
    bx0,bx1,by0,by1=x0+e,x1-e,y0+e,y1-e; A=np.float32([[(u1-u0)/(bx1-bx0),0,0],[0,(v1-v0)/(by1-by0),0]]); A[0,2]=u0-A[0,0]*bx0; A[1,2]=v0-A[1,1]*by0
    p=3; ox,oy=int(x0)-p,int(y0)-p; G=g[oy:int(y1)+p,ox:int(x1)+p].copy(); B=A.copy(); B[:,2]+=B[:,:2]@[ox,oy]; s=0.55*A[0,0]
    cc,B=cv2.findTransformECC(G,cv2.GaussianBlur(L,(0,0),s),B.astype(np.float32),cv2.MOTION_AFFINE,(3,400,1e-8),None,5 if k[0]=='B' else 3)
    B[:,2]-=B[:,:2]@[ox,oy]; print(k,'Deckung',round(cc,4),'Maßstab',B[0,0].round(3),B[1,1].round(3))
    M=np.float32([[1/Z,0,X0],[0,1/Z,Y0]]); C=B[:,:2]@M[:,:2]; C=np.c_[C,B[:,:2]@M[:,2]+B[:,2]].astype(np.float32); f=lambda I: cv2.warpAffine(I,C,(DW,DH),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP).clip(0,255)
    pa=f(a); pc=np.stack([f(m[...,i]*a) for i in range(3)],-1); D[...,:3]=D[...,:3]*(1-pa[...,None])+pc; D[...,3]=np.maximum(D[...,3],pa)
    P=np.maximum(P,cv2.warpAffine(cv2.GaussianBlur(a,(0,0),1.2),B.astype(np.float32),g.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP))
rgb=D[...,:3]/np.maximum(D[...,3:],1e-3); w=(D[...,3]>0.6); ix=cv2.distanceTransformWithLabels((~w).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(w); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=rgb[yy,xx]; rgb=np.where(w[...,None],rgb,lut[ix])
cv2.imwrite('decal_front.png',np.dstack([rgb,D[...,3]*255]).clip(0,255).astype(np.uint8)); np.save('printmask_front.npy',P); np.save('printmask_back.npy',np.zeros_like(P)); json.dump(dict(front=dict(x0=X0,x1=X1,y0=Y0,y1=Y1)),open('decal.json','w'))
v=cv2.resize(rgb.mean(-1)*D[...,3]+32*(1-D[...,3]),(X1-X0,Y1-Y0),interpolation=cv2.INTER_AREA); q=g[Y0:Y1,X0:X1]; cv2.imwrite('b.png',cv2.resize(np.hstack([q,v,np.abs(q-v)]).clip(0,255).astype(np.uint8),None,fx=1.6,fy=1.6))
