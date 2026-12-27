# Druck: dieselben Motive wie Folie 8 (dort Ecke für Ecke nachgezeichnet), hier per Bildabgleich auf dieses Foto gelegt
import cv2,json,numpy as np,shutil
from scipy.optimize import least_squares
J8=json.load(open('../sh8/decal.json')); J={}; o=[]
for n,win in (('front',(455,335,650,410)),('back',(425,300,640,850))):
    D=cv2.imread('../sh8/decal_%s.png'%n,-1).astype(np.float32); al=D[...,3]/255; ws=al*(D[...,:3].min(-1)>90); b=J8[n]; h,w=al.shape
    I=cv2.imread('roh_%s.png'%n).astype(np.float32); x0,y0,x1,y1=win; Z=np.clip((I[y0:y1,x0:x1].min(-1)-45)/(225-45),0,1)
    q=6; sm=cv2.resize(ws,(int(w/4),int(h/4)),interpolation=cv2.INTER_AREA); W0,H0=b['x1']-b['x0'],b['y1']-b['y0']
    def bild(t,A=None,k=1):
        A=sm if A is None else A; H_,W_=A.shape[:2]; bx0,bw,by0,bh=t[:4]*[100,100,100,100]; M=np.float32([[bw/W_*q,0,(bx0-x0)*q],[0,bh/H_*q,(by0-y0)*q]]); return cv2.warpAffine(A,M,((x1-x0)*q,(y1-y0)*q),flags=cv2.INTER_AREA)
    hk=np.ones_like(Z); 
    if n=='back':
        exec('A=lambda *q: np.array(q,float); '+[l for l in open('masse.py') if l.startswith("H['HU']")][0].replace("H['HU']",'HU')); X=np.arange(x0,x1); yk=np.interp(X,HU[:,0],HU[:,1]); hk=(np.arange(y0,y1)[:,None]>yk[None]+5).astype(np.float32)
    def f(t): R=cv2.resize(bild(t),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA); R=cv2.GaussianBlur(R,(0,0),abs(t[4])+.3)*t[5]; return ((R-Z)*hk).ravel()
    s=(2.6/2.55) if n=='front' else 1.; ys,xs=np.where(Z*hk>.5); c=(xs.mean()+x0,ys.mean()+y0); by,bx=np.where(sm>.5); fx=W0*s*(1 if n=='front' else 1.); 
    best=None
    for sy in ((1.,) if n=='front' else (.92,.97,1.02)):
        for sx in (.95,1.,1.05):
            a_,b_=W0*sx,H0*sy; t0=np.array([c[0]-bx.mean()/sm.shape[1]*a_,a_,c[1]-by.mean()/sm.shape[0]*b_,b_])/100; r=least_squares(f,np.r_[t0,1.2,1.],diff_step=2e-3,max_nfev=40); best=r if best is None or r.cost<best.cost else best
    t=best.x; bx0,bw,by0,bh=t[:4]*100; J[n]=dict(x0=bx0,x1=bx0+bw,y0=by0,y1=by0+bh); R=cv2.resize(bild(t),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA); print(n,J[n],'Breite x%.3f Höhe x%.3f'%(bw/W0,bh/H0),'Rest %.4f'%(best.cost*2/Z.size),'Deckung %.3f'%np.corrcoef((cv2.GaussianBlur(R,(0,0),abs(t[4])+.3)*hk).ravel(),(Z*hk).ravel())[0,1])
    shutil.copy('../sh8/decal_%s.png'%n,'decal_%s.png'%n)
    G=np.zeros((1024,1088),np.float32); g=cv2.warpAffine(cv2.resize(al,(w//4,h//4),interpolation=cv2.INTER_AREA),np.float32([[bw/(w//4)*4,0,bx0*4],[0,bh/(h//4)*4,by0*4]]),(1088*4,1024*4)); np.save('printmask_%s.npy'%n,cv2.resize(g,(1088,1024),interpolation=cv2.INTER_AREA))
    k=6 if n=='front' else 2; z=lambda a: cv2.resize((a*255).clip(0,255).astype(np.uint8),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); P=np.hstack if n=='back' else np.vstack; cv2.imwrite('dk_%s.png'%n,P([z(Z),z(R),z(abs(f(t).reshape(Z.shape)))]))
json.dump(J,open('decal.json','w'))
