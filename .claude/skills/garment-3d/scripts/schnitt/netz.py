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
ATW,ATH=4096,2048; PPM=1250.   # Texel je Meter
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
_pos={'rumpf_v':(16,16),'rumpf_h':(1220,16)}
def setz():
    x=16; out={}; h=0
    for t in ('rumpf_v','rumpf_h'):
        w=(BX[t][1]-BX[t][0])*PPM; out[t]=(x,16); x+=w[0]+24; h=max(h,w[1])
    y=16
    xs=x
    for t in T[2:]:
        w=(BX[t][1]-BX[t][0])*PPM; out[t]=(xs,y); y+=w[1]+20
    return out,h,xs,y
POS,HB_,XS,YE=setz()
UVN={t:((UV[t]-BX[t][0])*PPM+np.array(POS[t]))/np.array([ATW,ATH]) for t in T}     # 0..1, v nach oben
KR=F['kragen']; nk,mk=KR.shape[:2]
_l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([F['seam'],F['seam'][:1]]),axis=0),axis=1))]; _p=np.r_[0,np.cumsum(np.linalg.norm(np.diff(KR,axis=1),axis=2).mean(0))]
KUV=np.stack(np.broadcast_arrays((16+_l[:,None]*PPM)/ATW,(HB_+60+_p[None]*PPM)/ATH),-1)   # (nk+1, mk, 2)
if __name__=='__main__':
    print('Rumpfhöhe px',HB_,'Ärmelspalte x',XS,'Ende',max(((BX[t][1]-BX[t][0])*PPM)[0] for t in T[2:])+XS,'y',YE,'Kragen v',KUV[...,1].max()*ATH,'u',KUV[...,0].max()*ATW)
