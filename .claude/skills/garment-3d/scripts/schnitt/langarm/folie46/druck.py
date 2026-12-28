# Drucke von Folie 46 als eigene scharfe Auflagen: Deckung aus der Helligkeit, Farbe Sand aus dem Foto
import cv2,numpy as np,json
J={}; k=8
for n,(x0,y0,x1,y1),aus in (('front',(436,341,542,403),'front'),('back',(910,262,1248,386),'back')):
    p=cv2.imread('../kfol/46_15.png').astype(np.float32); S,tx,ty=np.load('lage_%s.npy'%n); r=p[y0:y1,x0:x1]; g=r.mean(2); bg=cv2.medianBlur(np.where(g>95,np.median(g[g<95]),g).astype(np.uint8),15).astype(np.float32); sand=np.percentile(g,99.0 if n=='front' else 90); al=np.clip((g-bg-6)/(sand-bg-10),0,1)
    L=cv2.resize(al,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); L=cv2.GaussianBlur(L,(0,0),1.4)
    roh=L.copy()
    if n=='front': lok=cv2.GaussianBlur(cv2.dilate(L,np.ones((21,21))),(0,0),7).clip(.45,1); L=np.clip((L/lok-.5)*3.0+.5,0,1)*np.clip(lok*1.15,0,1)
    else: L=np.clip((L-.5)*5.5+.5,0,1)
    nn,lb,st,_=cv2.connectedComponentsWithStats((L>.35).astype(np.uint8)); kl=np.isin(lb,[i for i in range(1,nn) if st[i,4]<(90 if n=='front' else 300)]); L[cv2.dilate(kl.astype(np.uint8),np.ones((9,9)))>0]=0
    if n=='front': L=np.maximum(L,np.clip((roh-.045)*2.6,0,.5))
    voll=(al>.93).astype(np.float32); f=lambda q: cv2.GaussianBlur(r*voll[...,None],(0,0),q)/np.maximum(cv2.GaussianBlur(voll,(0,0),q),1e-3)[...,None]; med=np.median(r[al>.95],0); C=np.where(cv2.GaussianBlur(voll,(0,0),1.2)[...,None]>.05,f(1.0),med); lu=(C-med).mean(2,keepdims=True); sand2=np.array([184.,215,237]) if n=='front' else med; C=(med*.3+sand2*.7)+lu*(.35 if n=='front' else .9)*np.clip(1-np.abs(lu)/60,0,1); C=cv2.resize(C.astype(np.float32),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)
    _v=cv2.erode(cv2.morphologyEx((al>.6).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3))),np.ones((3,3))).astype(np.float32); _m=cv2.GaussianBlur(g*_v,(0,0),4)/np.maximum(cv2.GaussianBlur(_v,(0,0),4),1e-3); fl=cv2.resize(np.clip(g-_m,-45,14)*_v,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); C=C+(0 if n=='front' else 1.05)*fl[...,None]
    rn=np.random.default_rng(3).normal(0,1,L.shape).astype(np.float32); ko=cv2.GaussianBlur(rn,(0,0),2.2); ko/=ko.std(); C=(C*(1+.012*ko[...,None])*np.array([1.02,1.045,1.065] if n=="back" else [1.0,1.02,1.03])).clip(0,255); cv2.imwrite('decal_%s.png'%aus,np.dstack([C,L*255]).astype(np.uint8)); print(n,'Sand BGR',med.round())
    T=lambda x,t: S*x+t; b_=[T(x0-.5,tx),T(x1-.5,tx),T(y0-.5,ty),T(y1-.5,ty)]
    if n=='front': mx,my=(b_[0]+b_[1])/2,(b_[2]+b_[3])/2; b_=[mx+(b_[0]-mx)*.963,mx+(b_[1]-mx)*.963,my+(b_[2]-my)*.963,my+(b_[3]-my)*.963]
    else: b_[3]=b_[2]+(b_[3]-b_[2])*.942
    J[n]=dict(zip(('x0','x1','y0','y1'),map(float,b_)))
    o=np.full(C.shape,(75,45,30),np.float32); o=o*(1-L[...,None])+C*L[...,None]; cv2.imwrite('dk_%s.png'%n,np.vstack([cv2.resize(r,(o.shape[1],o.shape[0]),interpolation=cv2.INTER_CUBIC),o]).clip(0,255))
json.dump(J,open('decal.json','w')); print(J)
