# Netz aus form.npz: Außenflächen (UV-Inseln), Innenseite, Säume, Kragen. Wird von bau.py und textur.py genutzt.
import numpy as np
F=np.load('form.npz'); u,v=F['u'],F['v']; NS,NA,NU,NQ=[int(F[k]) for k in ('NS','NA','NU','NQ')]; nf=int(F['nf'])
T=['rumpf_v','rumpf_h','arm_vL','arm_vR','arm_hL','arm_hR']
X={t:F[t+'_X'] for t in T}
def norm(Q,sg,flip=False):
    n=np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0)); n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-12; m=np.median(n[...,1])*sg; return n if m>0 else -n
SG={t:(-1 if t.split('_')[1][0]=='v' else 1) for t in T}
# Inseln: Bogenlängen als UV (Meter), damit die Flanken genug Pixel bekommen
def laenge(Q):
    d=np.linalg.norm(np.diff(Q,axis=1),axis=2); U=np.c_[np.zeros(len(Q)),np.cumsum(d,1)]; c=Q.shape[1]//2; U=U-U[:,c:c+1]
    e=np.linalg.norm(np.diff(Q,axis=0),axis=2); W=np.r_[np.zeros((1,Q.shape[1])),np.cumsum(e,0)]; r=len(Q)//2; W=W-W[r:r+1]; return U,W
ATW,ATH=4096,3712; PPM=1880.   # Texel je Meter
LAY={}
def platz():
    UV={}; boxes={}
    for t in T:
        U,W=laenge(X[t]); z=X[t][...,2]
        if t.startswith('rumpf'): W=W+(W[-1:]*0)   # echte Bogenlänge, damit die Schulter genug Pixel hat
        else:
            if t.endswith('L'): U=-U if np.median(np.diff(X[t][...,0],axis=1))<0 else U
            W=-W
        UV[t]=np.stack([U,W],-1); boxes[t]=(UV[t].min((0,1)),UV[t].max((0,1)))
    return UV,boxes
UV,BX=platz()
def arap(Q,uv0,it=40):   # Abwicklung mit möglichst gleicher Größe in jeder Richtung, Start: Bogenlängen
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    n,m=Q.shape[:2]; P=Q.reshape(-1,3); u0=uv0.reshape(-1,2).copy(); i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T_=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    e1=P[T_[:,1]]-P[T_[:,0]]; e2=P[T_[:,2]]-P[T_[:,0]]; l1=np.linalg.norm(e1,axis=1); ar=np.linalg.norm(np.cross(e1,e2),axis=1); ok=(l1>1e-6)&(ar>1e-10); T_=T_[ok]; e1,e2,l1,ar=e1[ok],e2[ok],l1[ok],ar[ok]
    loc=np.zeros((len(T_),3,2)); loc[:,1,0]=l1; loc[:,2,0]=(e1*e2).sum(1)/l1; loc[:,2,1]=ar/l1
    f=np.sign(np.median((u0[T_[:,1],0]-u0[T_[:,0],0])*(u0[T_[:,2],1]-u0[T_[:,0],1])-(u0[T_[:,2],0]-u0[T_[:,0],0])*(u0[T_[:,1],1]-u0[T_[:,0],1]))); loc[...,1]*=f
    pr=((0,1,2),(1,2,0),(2,0,1)); W_=[]
    for p,q,r in pr: A=loc[:,p]-loc[:,r]; B=loc[:,q]-loc[:,r]; W_.append(np.clip((A*B).sum(1)/np.maximum(np.abs(A[:,0]*B[:,1]-A[:,1]*B[:,0]),1e-9),0.02,12))
    N_=n*m; R=[];C_=[];V=[]
    for (p,q,r),w in zip(pr,W_): I,J=T_[:,p],T_[:,q]; R+=[I,J,I,J]; C_+=[I,J,J,I]; V+=[w,w,-w,-w]
    L=sp.csr_matrix((np.concatenate(V),(np.concatenate(R),np.concatenate(C_))),shape=(N_,N_)); L=L+sp.identity(N_)*1e-6; so=sl.splu(L.tocsc()); U=u0.copy()
    for _ in range(it):
        S=np.zeros((len(T_),2,2))
        for (p,q,r),w in zip(pr,W_): du=U[T_[:,p]]-U[T_[:,q]]; dl=loc[:,p]-loc[:,q]; S+=w[:,None,None]*du[:,:,None]*dl[:,None,:]
        th=np.arctan2(S[:,1,0]-S[:,0,1],S[:,0,0]+S[:,1,1]); c,s=np.cos(th),np.sin(th); b=1e-6*U
        for (p,q,r),w in zip(pr,W_):
            dl=loc[:,p]-loc[:,q]; g=w[:,None]*np.stack([c*dl[:,0]-s*dl[:,1],s*dl[:,0]+c*dl[:,1]],1); np.add.at(b,T_[:,p],g); np.add.at(b,T_[:,q],-g)
        U=so.solve(b)
    a_=U-U.mean(0); b_=u0-u0.mean(0); H=a_.T@b_; t=np.arctan2(H[0,1]-H[1,0],H[0,0]+H[1,1]); U=a_@np.array([[np.cos(t),np.sin(t)],[-np.sin(t),np.cos(t)]])
    J=[]; 
    for K_ in (u0,U): d1=K_[T_[:,1]]-K_[T_[:,0]]; d2=K_[T_[:,2]]-K_[T_[:,0]]; M=np.stack([d1,d2],2)@np.linalg.inv(np.stack([loc[:,1],loc[:,2]],2)); s_=np.linalg.svd(M,compute_uv=False); J.append((np.percentile(s_[:,1],2),np.percentile(s_[:,0],98)))
    print('Abwicklung kleinste/größte Dichte vorher %.2f/%.2f nachher %.2f/%.2f'%(*J[0],*J[1])); return U.reshape(n,m,2)
import os,hashlib
_h=hashlib.md5(b'2'+b''.join(X[t].tobytes() for t in T)).hexdigest()
if os.path.exists('uv.npz') and str(np.load('uv.npz')['h'])==_h: _z=np.load('uv.npz'); UV={t:_z[t] for t in T}
else: UV={t:arap(X[t],UV[t]) for t in T}; np.savez('uv.npz',h=_h,**UV)
BX={t:(UV[t].min((0,1)),UV[t].max((0,1))) for t in T}
_pos={'rumpf_v':(16,16),'rumpf_h':(1220,16)}
def setz():   # Rumpf oben nebeneinander, darunter die vier Ärmel, rechts daneben der Kragen
    x=16; out={}; h=0
    for t in ('rumpf_v','rumpf_h'): w=(BX[t][1]-BX[t][0])*PPM; out[t]=(x,16); x+=w[0]+24; h=max(h,w[1])
    x2=16; h2=0
    for t in T[2:]: w=(BX[t][1]-BX[t][0])*PPM; out[t]=(x2,h+44); x2+=w[0]+24; h2=max(h2,w[1])
    return out,h,x2,h+44+h2
POS,HB_,XS,YE=setz()
UVN={t:((UV[t]-BX[t][0])*PPM+np.array(POS[t]))/np.array([ATW,ATH]) for t in T}     # 0..1, v nach oben
# Kapuze: außen (HO) und innen (HI) unter dem Rumpf rechts neben den Ärmeln, möglichst gleichmäßig abgewickelt
HZ=np.load('haube.npz'); HO,HI=HZ['OUT'],HZ['INN']; HNO,HNT,HNI,HH=[int(HZ[k]) for k in ('NO','NT','NI','hint')]; HN=HNI-15   # HN: Zeile der Nackennaht
def _reihe(Q): d=np.linalg.norm(np.diff(Q,axis=1),axis=2); V=np.c_[np.zeros(len(Q)),np.cumsum(d,1)]; e=np.linalg.norm(np.diff(Q,axis=0),axis=2); U=np.r_[np.zeros((1,Q.shape[1])),np.cumsum(e,0)]; U=U-U[HH:HH+1]; return np.stack([U,-V],-1)
_hh=hashlib.md5(b'3'+HO.tobytes()+HI.tobytes()).hexdigest()
if os.path.exists('uvh.npz') and str(np.load('uvh.npz')['h'])==_hh: _z=np.load('uvh.npz'); UO,UI=_z['o'],_z['i']
else: UO=arap(HO,_reihe(HO)); UI=arap(HI[:,:HN+8],_reihe(HI[:,:HN+8])); np.savez('uvh.npz',h=_hh,o=UO,i=UI)
_t=np.array([ATW,ATH]); _so,_si=UO.max((0,1))-UO.min((0,1)),UI.max((0,1))-UI.min((0,1)); PO_=(XS+30,HB_+60); PI_=(XS+30,HB_+90+_so[1]*PPM)
HUO=((UO-UO.min((0,1)))*PPM+PO_)/_t; HUI=((UI-UI.min((0,1)))*PPM+PI_)/_t
if __name__=='__main__': print('Ende y',YE,'Kapuze außen',(_so*PPM).round(),'innen',(_si*PPM).round(),'Platz bis',(np.array(PI_)+_si*PPM).round(),'von',ATW,ATH)
