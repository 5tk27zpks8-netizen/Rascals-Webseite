# Folie 15: Umriss-Schriftzug RASCALS (aus dem Foto nachgezogen, linien.py) und HELLENSTEIN in Rot. Strichstärke und Farbe werden gegen das Foto gerechnet.
import numpy as np, cv2, json
from linien import Z as LZ
O=np.load('linien.npz'); J=json.load(open('lage.json')); s,tx,ty=J['s'],J['tx'],J['ty']
X0,Y0,X1,Y1=88.,98.,526.,342.   # Ausschnitt in Fotopixeln
def tx_(): # HELLENSTEIN: Striche je Buchstabe, Grundlinie wie im Foto
    t,b=293.2,305.0; m=(t+b)/2; r=1.7; L=[]
    def E(x,w): L.extend([[(x+w,t),(x,t),(x,b),(x+w,b)],[(x,m),(x+w*.86,m)]])
    def N(x,w): L.append([(x,b),(x,t),(x+w,b),(x+w,t)])
    L+= [[(223.7,t),(223.7,b)],[(229.5,t),(229.5,b)],[(223.7,m),(229.5,m)]]; E(240.8,5.0); L+=[[(257.0,t),(257.0,b),(262.2,b)],[(273.0,t),(273.0,b),(277.9,b)]]; E(288.7,5.1); N(304.3,6.1)
    x,w=321.7,5.7; L.append([(x+w,t+1.9),(x+w-.5,t+.6),(x+w-r,t),(x+r,t),(x+.5,t+.6),(x,t+r),(x,m-r-.2),(x+.5,m-.7),(x+r,m-.1),(x+w-r,m+.1),(x+w-.5,m+.7),(x+w,m+r+.2),(x+w,b-r),(x+w-.5,b-.6),(x+w-r,b),(x+r,b),(x+.5,b-.6),(x,b-1.9)])
    L+=[[(337.7,t),(344.6,t)],[(341.1,t),(341.1,b)]]; E(355.2,5.2); L.append([(371.8,t),(371.8,b)]); N(383.5,5.9); return L
def male(ko,w,k):   # Deckung in k-facher Fotoauflösung
    A=np.zeros((int((Y1-Y0)*k),int((X1-X0)*k)),np.uint8)
    for v,zu in ko: cv2.polylines(A,[np.round(((np.array(v,float)+.5-[X0,Y0])*k-.5)*16).astype(np.int32)],bool(zu),255,max(int(round(w*k)),1),cv2.LINE_AA,4)
    return A.astype(np.float32)/255
ARM=('R_a','R_c','R_d','R_g','S_d','S_e','S_f'); RAS=[(O[k],LZ[k][1] if k in LZ else 0) for k in O.files if k not in ARM+('R_b2',)]; AE=[(O[k],0) for k in ARM]; DUENN=[(O['R_b2'],0)]; HEL=[(v,0) for v in tx_()]
# Lage und Dehnung des Stoffs unter dem Druck: Strichbreite gilt auf dem Stoff, nicht in der Vorderansicht (sonst werden Striche an den Faltenwänden dick)
from scipy.interpolate import LinearNDInterpolator as LNI
def feld():
    F=np.load('form.npz',allow_pickle=True); r={}; EL=float(__import__('os').environ.get('TEE_EL','0.141'))
    for n in ('rumpf_v','arm_vL','arm_vR'):
        Ph=(F[n+'_Ph']+.5-[tx,ty])/s; X=F[n+'_X']; a=np.stack([np.gradient(Ph,axis=0),np.gradient(Ph,axis=1)],-1); b=np.stack([np.gradient(X,axis=0),np.gradient(X,axis=1)],-1)
        dt=np.linalg.det(a); g=np.abs(dt)>1e-3; M=b[g]@np.linalg.inv(a[g]); G=np.einsum('nki,nkj->nij',M,M)*(870/s*s/1.48*1.0/1.0)**2 if 0 else np.einsum('nki,nkj->nij',M,M); r[n]=[Ph[g],G,(Ph,X)]
    c=np.median(np.sqrt(np.abs(np.linalg.det(r['rumpf_v'][1][(np.abs(r['rumpf_v'][0]-[311,200])<[90,60]).all(1)])))); out={}
    for n,(q,G,(Ph,X)) in r.items():
        Gi=np.linalg.inv(G/c+np.eye(2)*1e-3); pr=np.stack([(533+870*X[...,0]+.5-tx)/s,(518-870*X[...,2]-870*EL*X[...,1]+.5-ty)/s],-1); out[n]=(LNI(q,Gi.reshape(-1,4)),LNI(pr.reshape(-1,2),(Ph-pr).reshape(-1,2)) if n!='rumpf_v' else None)
    return out
def dicht(v,zu,h=.5):
    v=np.array(v,float); v=np.vstack([v,v[:1]]) if zu else v; L_=[]
    for a,b in zip(v[:-1],v[1:]): n_=max(int(np.hypot(*(b-a))/h),1); L_.append(a+(b-a)*np.arange(n_)[:,None]/n_)
    return np.vstack(L_+[v[-1:]])
def male_stoff(ko,w,k,FE,teile):
    A=np.zeros((int((Y1-Y0)*k),int((X1-X0)*k)),np.uint8); from scipy.ndimage import gaussian_filter1d as gf
    for v,zu in ko:
        q=dicht(v,zu); t=np.gradient(q,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; nn=np.stack([-t[:,1],t[:,0]],1); fa=np.full(len(q),np.nan)
        for te in teile:
            gi=FE[te][0](q); f_=np.sqrt(np.maximum(gi[:,0]*nn[:,0]**2+(gi[:,1]+gi[:,2])*nn[:,0]*nn[:,1]+gi[:,3]*nn[:,1]**2,0)); fa=np.where(np.isfinite(fa),fa,f_)
        fa=np.where(np.isfinite(fa),fa,1.); fa=np.clip(gf(fa,2.0,mode='nearest'),.28,1.05)
        z=np.round(((q+.5-[X0,Y0])*k-.5)*16).astype(np.int32)
        for i in range(len(q)-1): cv2.line(A,tuple(map(int,z[i])),tuple(map(int,z[i+1])),255,max(int(round(w*k*(fa[i]+fa[i+1])/2)),2),cv2.LINE_AA,4)
    return A.astype(np.float32)/255
def ruecke(ko,FE):   # Ärmel hängt im Modell etwas anders als im Foto: Linien so auf den Stoff legen, dass sie von vorn wieder an der Stelle des Fotos stehen
    r=[]
    for v,zu in ko:
        q=dicht(v,zu,1.); d=np.full(q.shape,np.nan)
        for te in ('arm_vL','arm_vR'): e=FE[te][1](q); d=np.where(np.isfinite(d),d,e)
        g=np.isfinite(d[:,0]); i=np.arange(len(q)); d=np.stack([np.interp(i,i[g],d[g,c]) for c in (0,1)],1) if g.any() else np.zeros_like(q); r.append((q+np.clip(d,-7,7),0))
    return r
p=cv2.imread('roh_7.png')[...,::-1].astype(np.float32)[int(Y0):int(Y1),int(X0):int(X1)]
def fit(ko,ws,box):
    y0,y1,x0,x1=[int(v) for v in (box[1]-Y0,box[3]-Y0,box[0]-X0,box[2]-X0)]; P=p[y0:y1,x0:x1]; best=None
    for w in ws:
        A=cv2.resize(male(ko,w,8),(p.shape[1],p.shape[0]),interpolation=cv2.INTER_AREA); mk=(cv2.dilate((A>.02).astype(np.uint8),np.ones((5,5)))==0)[...,None].astype(np.float32); bg=cv2.GaussianBlur(p*mk,(0,0),6)/np.maximum(cv2.GaussianBlur(np.repeat(mk,3,2),(0,0),6),1e-3)
        for q in (.5,.65,.8,.95,1.1):
            a=cv2.GaussianBlur(A,(0,0),q)[y0:y1,x0:x1]; b=bg[y0:y1,x0:x1]; c=((P-b*(1-a[...,None]))*a[...,None]).sum((0,1))/(a**2).sum(); r=float(np.abs(P-b*(1-a[...,None])-c*a[...,None])[a>.05].mean())
            if best is None or r<best[0]: best=(r,w,q,c.round().tolist())
    return best
if __name__=='__main__':
    lin=lambda q: np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4)
    a_=fit(RAS,(1.0,1.2,1.4,1.6,1.8,2.0,2.3),(160,100,460,285)); b_=fit(HEL,(1.4,1.7,2.0,2.3,2.6),(218,288,394,310)); print('Umriss',a_); print('Rot',b_)
    WU,WR=1.85,2.0; k=3000/(X1-X0); FE=feld(); RU,AT=('rumpf_v',),('arm_vL','arm_vR'); A=np.maximum(male_stoff(RAS,WU,k,FE,RU),male_stoff(DUENN,WU*.8,k,FE,RU)); AAr=male_stoff(AE,WU,k,FE,RU); AA=male_stoff(ruecke(AE,FE),WU,k,FE,AT); A2=male_stoff(ruecke(RAS+DUENN,FE),WU,k,FE,AT); H_,W_=A.shape
    _y=np.arange(H_)[:,None]/k+Y0; _x=np.arange(W_)[None]/k+X0; _s=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); _aus=(1-_s(298,336,_y)*(_x<200)); AA=AA*_aus; AAr=AAr*_aus; ob_=1-_s(221.5,223.5,_y); aus_=((_x<130.5)|(_x>492.5)); BA,AR=np.maximum(A,AAr*np.maximum(ob_,aus_)),np.maximum(AA,A2*ob_); A=np.maximum(BA,AR); R=male([((np.array(v,float)-[306.4,299.1])*.965+[306.4,299.1],z_) for v,z_ in HEL],WR*.98,k)
    cu,cr=np.array(fit(RAS,(WU,),(160,100,460,285))[3]),np.array(fit(HEL,(WR,),(218,288,394,310))[3]); cr=np.array([110.,38.,28.]); print('Farben',cu,cr)
    rn=np.random.default_rng(3); g=sum(v*(lambda z:z/z.std())(cv2.GaussianBlur(rn.normal(0,1,A.shape).astype(np.float32),(0,0),q)) for q,v in ((1.6,.018),(5,.012)))
    # im Schatten der Achselfalte ist der Druck im Foto dunkler: Helligkeit entlang der Linie aus dem Foto
    pk=cv2.GaussianBlur(p.max(-1),(0,0),.6); A1=cv2.resize(A,(p.shape[1],p.shape[0]),interpolation=cv2.INTER_AREA); w=np.clip(A1-.25,0,1); hell=cv2.GaussianBlur(pk*w,(0,0),3)/np.maximum(cv2.GaussianBlur(w,(0,0),3),1e-4); ok=cv2.GaussianBlur(w,(0,0),3)>.01; ref=np.median(hell[ok&(np.abs(np.arange(p.shape[1])[None]+X0-311)<130)]); f=np.where(ok,np.clip(hell/ref,.34,1.06),.34); f=cv2.resize(cv2.GaussianBlur(f.astype(np.float32),(0,0),1.5),(W_,H_),interpolation=cv2.INTER_CUBIC); print('Helligkeit Falte',f.min(),f.max())
    f=np.where((_x>140)&(_x<482),np.maximum(f,.8),f)*(0.94+0.20*np.clip((_y-105)/200,0,1)); gr=(lambda z:z/z.std())(cv2.GaussianBlur(rn.normal(0,1,A.shape).astype(np.float32),(0,0),2.6)); C=np.where(R[...,None]>A[...,None],cr*(1+.07*gr[...,None]),cu*f[...,None])*(1+g[...,None]); R=R*(1-.10*np.clip(gr,0,2)); al=np.maximum(A,R)
    cv2.imwrite('decal_front.png',np.dstack([C[...,::-1].clip(0,255),np.maximum(BA,R)*255]).astype(np.uint8)); cv2.imwrite('decal_arm.png',np.dstack([C[...,::-1].clip(0,255),AR*255]).astype(np.uint8)); T=lambda x,t: x*s+t
    json.dump(dict(front=dict(x0=T(X0,tx)-.5,x1=T(X1,tx)-.5,y0=T(Y0,ty)-.5,y1=T(Y1,ty)-.5)),open('decal.json','w'))
    M=np.float32([[s/k,0,T(X0,tx)-.5],[0,s/k,T(Y0,ty)-.5]]); d=cv2.dilate((al>.1).astype(np.uint8),np.ones((15,15))).astype(np.float32); P=cv2.warpAffine(cv2.GaussianBlur(d,(0,0),7),M,(1088,1024),flags=cv2.INTER_AREA); np.save('printmask_front.npy',P); np.save('printmask_back.npy',P*0)
    a1=cv2.GaussianBlur(cv2.resize(al,(p.shape[1],p.shape[0]),interpolation=cv2.INTER_AREA),(0,0),.65)[...,None]; c1=cv2.resize(C.astype(np.float32),(p.shape[1],p.shape[0]),interpolation=cv2.INTER_AREA); m=(a1>.03).astype(np.float32); bg=cv2.GaussianBlur(p*(1-m),(0,0),5)/np.maximum(cv2.GaussianBlur(np.repeat(1-m,3,2),(0,0),5),1e-3); v=bg*(1-a1)+c1*a1
    u=lambda q: cv2.resize((255*(q/255).clip(0,1)**.6).astype(np.float32),None,fx=4.4,fy=4.4,interpolation=cv2.INTER_CUBIC); cv2.imwrite('g1.png',np.vstack([u(p),u(v)])[...,::-1].clip(0,255))
