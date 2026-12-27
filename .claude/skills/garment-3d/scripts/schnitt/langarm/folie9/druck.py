# Druck von Folie 9: Schriftzug als Vektorkanten aus dem Foto, Helm aus dem Vereinslogo (4K), auf Lage und Farben des Fotos gelegt
import cv2,numpy as np,json
from scipy.optimize import minimize
x0,y0,x1,y1=104,92,316,243; k=10; p=cv2.imread('../kfol/9_11.png').astype(np.float32); r=p[y0:y1,x0:x1]; g=r.mean(2); h,w=g.shape; S,tx,ty=np.load('lage_front.npy')
hell=g>120; f=lambda q: cv2.GaussianBlur(g*hell,(0,0),q)/np.maximum(cv2.GaussianBlur(hell.astype(np.float32),(0,0),q),1e-3); bg=np.where(cv2.GaussianBlur(hell.astype(np.float32),(0,0),4)>.15,f(4),f(12))
sat=r.max(2)-r.min(2); navy=np.median(r[cv2.erode((g<60).astype(np.uint8),np.ones((3,3)))>0],0); rot=np.median(r[(r[...,2]>170)&(r[...,1]<50)],0); navy=navy*1.22; print('navy',navy,'rot',rot)
al=np.clip((bg-g)/(bg-navy.mean()),0,1); hx0,hy0,hx1,hy1=148-x0,171-y0,270-x0,242-y0; yy,xx=np.mgrid[0:h,0:w]; hel=(xx>hx0)&(xx<hx1)&(yy>hy0+np.where(xx<hx0+18,26,0))
# --- Buchstaben
a=np.where(hel,0,al); L=cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); L=cv2.GaussianBlur(L,(0,0),1.8); L=L+(L-cv2.GaussianBlur(L,(0,0),9))*.5
cs,hi=cv2.findContours((L>.5).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); D=np.zeros((h*k*2,w*k*2),np.uint8)
def sauber(c,e):
    q=cv2.approxPolyDP(c,e,True)[:,0].astype(float); c=c[:,0].astype(float); n=len(q)
    if n<3: return q
    ix=[int(np.argmin(np.abs(c-v).sum(1))) for v in q]; G=[]   # Kanten als Ausgleichsgeraden, Ecken als deren Schnitt
    for i in range(n):
        a_,b_=ix[i],ix[(i+1)%n]; s=c[a_:b_+1] if b_>a_ else np.vstack([c[a_:],c[:b_+1]]); m=max(int(len(s)*.18),1); s=s[m:-m] if len(s)>8 else s; ce=s.mean(0); d=np.linalg.svd(s-ce)[2][0] if len(s)>2 else q[(i+1)%n]-q[i]; G.append((ce,d/np.linalg.norm(d)))
    o=[]
    for i in range(n):
        (c1,d1),(c2,d2)=G[i-1],G[i]; M=np.array([d1,-d2]).T; v=q[i]
        if abs(np.linalg.det(M))>.2: z=c1+d1*np.linalg.solve(M,c2-c1)[0]; v=z if np.hypot(*(z-v))<e*2.2 else v
        o.append(v)
    return np.array(o)
nb=0
for i,c in sorted(enumerate(cs),key=lambda t: hi[0][t[0]][3]>=0):
    A_=cv2.contourArea(c); innen=hi[0][i][3]>=0
    if A_<(60 if innen else 1500): continue
    gross=cv2.boundingRect(c)[3]>230
    if not gross and (not innen or cv2.boundingRect(cs[hi[0][i][3]])[3]<=230): continue
    q=sauber(c,9.0 if innen and A_<9000 else 5.0); cv2.fillPoly(D,[np.round((q+.5)*2*16).astype(np.int32)],0 if innen else 255,cv2.LINE_AA,4); nb+=not innen

# HELLENSTEIN: im Foto nur 14 Pixel hoch, daher Glyphen der Schrift Graduate (OFL) je Buchstabe affin auf das Foto gelegt
from PIL import Image,ImageDraw,ImageFont
fo=ImageFont.truetype('/home/user/Rascals-Webseite/teamshop-3d/assets-src/fonts/Graduate-Regular.ttf',220); kl=sorted([cv2.boundingRect(c) for i,c in enumerate(cs) if hi[0][i][3]<0 and cv2.contourArea(c)>1500 and cv2.boundingRect(c)[3]<=230]); print('klein',len(kl)); KT=np.zeros((h*k,w*k),np.float32)
for ch,(bx,by,bw,bh) in zip('HELLENSTEIN',kl):
    bb=fo.getbbox(ch); im=Image.new('L',(bb[2]-bb[0]+60,bb[3]-bb[1]+60)); ImageDraw.Draw(im).text((30-bb[0],30-bb[1]),ch,255,font=fo); G=np.array(im).astype(np.float32)/255; gw,gh=bb[2]-bb[0],bb[3]-bb[1]
    X0_,Y0_=bx//k-3,by//k-3; ww,hh=bw//k+8,bh//k+8; ziel_=a[Y0_:Y0_+hh,X0_:X0_+ww]; m0=np.array([bw/k/gw,0,bx/k-X0_-30*bw/k/gw,0,bh/k/gh,by/k-Y0_-30*bh/k/gh]); sc_=np.array([.004,.004,.4,.004,.004,.4,2.])
    def ren(t,zz,fein=False):
        d_=max(t[6]*sc_[6]+5,0); Gd=G if d_<.5 else np.clip((cv2.GaussianBlur(cv2.dilate(G,cv2.getStructuringElement(2,(2*int(np.ceil(d_))+1,)*2)),(0,0),.8)-.5)*2+.5,0,1)
        q_=m0+t[:6]*sc_[:6]; M_=np.float32([[q_[0]*zz,q_[1]*zz,q_[2]*zz+(zz-1)/2],[q_[3]*zz,q_[4]*zz,q_[5]*zz+(zz-1)/2]]); src=Gd if fein else cv2.GaussianBlur(Gd,(0,0),.55/m0[4]); return cv2.warpAffine(src,M_,(ww*zz,hh*zz),flags=cv2.INTER_AREA if fein else cv2.INTER_LINEAR)
    fe_=lambda t: float(((ren(t,1)-ziel_)**2).mean()+2e-5*(t[6]**2)); o_=min((minimize(fe_,np.r_[z0,z1,0,z2,0,0,z3],method='Powell',options=dict(maxiter=30)) for z0,z1,z2,z3 in ((0,0,0,0),(0,0,0,2),(0,1,-1,1),(0,-1,1,1))),key=lambda o_:o_.fun); o_=minimize(fe_,o_.x,method='Nelder-Mead',options=dict(maxiter=800)); print(ch,'%.4f'%o_.fun,'Strich +%.1f'%(o_.x[6]*2+5),end='; ')
    P_=ren(o_.x+np.r_[np.zeros(6),1.6],k*2,True); P_=cv2.resize(P_,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); KT[Y0_*k:Y0_*k+P_.shape[0],X0_*k:X0_*k+P_.shape[1]]=np.maximum(KT[Y0_*k:Y0_*k+P_.shape[0],X0_*k:X0_*k+P_.shape[1]],P_)
print('Buchstaben',nb); T=np.maximum(cv2.resize(D,(w*k,h*k),interpolation=cv2.INTER_AREA).astype(np.float32)/255,KT)
# --- Helm
Lg=cv2.imread('/home/user/Rascals-Webseite/public/rascals-logo-transparent-4k.png',-1).astype(np.float32); Lg=cv2.resize(Lg,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); LA=Lg[...,3]/255; ys,xs=np.where(LA>.5); Lg=Lg[ys.min()-4:ys.max()+5,xs.min()-4:xs.max()+5]; LA=Lg[...,3]/255; LC=Lg[...,:3]; H_,W_=LA.shape
an=np.array([[72,35,32],[24,22,206],[255,255,255],[24,26,158],[138,62,48]],float); zi=np.array([navy,rot,[250,250,250],[22,12,150],[78,46,22]]); K=np.linalg.lstsq(np.c_[an,np.ones(5)],zi,rcond=None)[0]; LC=(LC@K[:3]+K[3]).clip(0,255).astype(np.float32); print('Farbzuordnung Fehler',np.abs(np.c_[an,np.ones(5)]@K-zi).max().round(1))
def lege(q,z): M=np.float32([[q[0],q[1],q[2]],[q[3],q[4],q[5]]]); M=M*z; M[:,2]+=(z-1)/2; ar=cv2.INTER_AREA; return M
klein=8; s0=(258-153)/W_; q0=np.array([s0,0,153-x0,0,s0,176-y0+1.]); z=3; zf=cv2.resize(r,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC); hm=cv2.resize(hel.astype(np.float32),None,fx=z,fy=z)>.5; bgz=cv2.resize(cv2.GaussianBlur(np.where(al[...,None]<.1,r,np.median(r[al<.05],0)).astype(np.float32),(0,0),5),None,fx=z,fy=z)
bA,bC=cv2.GaussianBlur(LA,(0,0),.42/s0),cv2.GaussianBlur(LC*LA[...,None],(0,0),.42/s0)
def bild(q):
    M=lege(q,z); a_=cv2.warpAffine(bA,M,(w*z,h*z),flags=cv2.INTER_LINEAR); c_=cv2.warpAffine(bC,M,(w*z,h*z),flags=cv2.INTER_LINEAR); return bgz*(1-a_[...,None])+c_
sk=np.array([1e-3,1e-3,1,1e-3,1e-3,1]); fe=lambda t: float((np.abs(bild(q0+t*sk)-zf)[hm].clip(0,120)**1.3).mean()); t=np.zeros(6); best=(fe(t),t)
for sx in np.linspace(.92,1.1,7):
    for dx in (-5,-2.5,0,2.5):
        for dy in (-4,-2,0,2): t=np.array([s0*1e3*(sx-1),0,dx,0,s0*1e3*(sx-1),dy]); e=fe(t); best=min(best,(e,t),key=lambda v:v[0])
o=minimize(fe,best[1],method='Powell',options=dict(maxiter=40,xtol=1e-3)); o=minimize(fe,o.x,method='Nelder-Mead',options=dict(maxiter=600)); q=q0+o.x*sk; print('Helm Fehler',round(best[0],2),'->',round(o.fun,2),q.round(4),'Drehung',np.degrees(np.arctan2(q[3],q[0])).round(2))
M=lege(q,k); hA=cv2.warpAffine(LA,M,(w*k,h*k),flags=cv2.INTER_AREA).clip(0,1); hC=cv2.warpAffine(LC*LA[...,None],M,(w*k,h*k),flags=cv2.INTER_AREA)
d=cv2.distanceTransform((hA<.5).astype(np.uint8),2,5); rand=np.clip((8.5-d)/2.5,0,1)*.75; aH=np.maximum(hA,rand); cH=(hC+(1-hA)[...,None]*rand[...,None]*np.array([246,244,243]))/np.maximum(hA+(1-hA)*rand,1e-3)[...,None]; aH=hA+(1-hA)*rand
C=np.where(aH[...,None]>.004,cH,navy); Al=np.maximum(aH,T); rn=np.random.default_rng(3).normal(0,1,Al.shape).astype(np.float32); ko=cv2.GaussianBlur(rn,(0,0),2.2); ko/=ko.std()
dun=(C.mean(2,keepdims=True)<90); C=C*(1+.03*ko[...,None])+ko[...,None]*1.2*dun; C=C.clip(0,255); cv2.imwrite('decal_front.png',np.dstack([C,Al*255]).clip(0,255).astype(np.uint8))
tf=lambda v,t: S*v+t; J={'front':dict(x0=float(tf(x0-.5,tx)),x1=float(tf(x1-.5,tx)),y0=float(tf(y0-.5,ty)),y1=float(tf(y1-.5,ty)))}; b=dict(J['front']); _m=.5*(b['x0']+b['x1']); J['front']=dict(x0=_m+.97*(b['x0']-_m),x1=_m+.97*(b['x1']-_m),y0=b['y0']-1,y1=b['y1']-10); json.dump(J,open('decal.json','w')); print(b)
MM=np.float32([[(b['x1']-b['x0'])/(w*k),0,b['x0']],[0,(b['y1']-b['y0'])/(h*k),b['y0']]]); pm=cv2.warpAffine(cv2.GaussianBlur(Al,(0,0),4),MM,(1088,1024)); pm=np.maximum(pm,0); np.save('printmask_front.npy',cv2.dilate((pm>.12).astype(np.uint8),cv2.getStructuringElement(2,(5,5))).astype(np.float32)); np.save('printmask_back.npy',np.zeros((1024,1088),np.float32))
bgk=cv2.resize(bg,(w*k,h*k))[...,None]*np.ones(3); cv2.imwrite('dk.png',np.vstack([cv2.resize(r,(w*k,h*k),interpolation=cv2.INTER_CUBIC),bgk*(1-Al[...,None])+C*Al[...,None]]).clip(0,255).astype(np.uint8)[::1,::1])
