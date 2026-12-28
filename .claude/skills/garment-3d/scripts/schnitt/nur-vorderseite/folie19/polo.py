# Folie 19 (nach Folie 18): Umlegekragen (Steg innen, Blatt außen), Knopfleiste und Knöpfe. Kanten im Foto gemessen, Tiefe aus dem Rumpf. Läuft nach form.py, vor textur.py
import numpy as np, os
from scipy.interpolate import PchipInterpolator as PC, griddata
from scipy.ndimage import gaussian_filter1d as g1, gaussian_filter as gf
from scipy.spatial import cKDTree as KD
import netz as N
E=lambda k,d: float(os.environ.get(k,d)); K,X0,Y0=870.,533.,505.; SA,CA=np.sin(np.radians(8.)),np.cos(np.radians(8.)); YC=0.018
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
Zf=lambda P: np.atleast_2d(np.array(P,float))*.635+[177.9,57.0]; un=lambda a: a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def kurve(P): P=np.array(P,float); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; f=PC(l/l[-1],P); return lambda t: f(np.clip(t,0,1))
VER=E('PO_VER',13.0)   # Rumpf steht im Bild 13 px höher als seine Fotolage
welt=lambda q,y: np.stack([(q[...,0]-X0)/K,y,((Y0-q[...,1]+VER-2.2)/K-(y-YC)*SA)/CA],-1)      # Fotolage + Tiefe -> Raum
Xv,Xh=N.X['rumpf_v'],N.X['rumpf_h']; nv,nh=N.norm(Xv,-1),N.norm(Xh,1); seam=N.F['seam']; nf=int(N.F['nf']); n=len(seam)
def fein(Q,k=3):
    a=np.linspace(0,len(Q)-1,(len(Q)-1)*k+1); i=np.minimum(a.astype(int),len(Q)-2); t=(a-i)[:,None,None]; Q=Q[i]*(1-t)+Q[i+1]*t; b=np.linspace(0,Q.shape[1]-1,(Q.shape[1]-1)*k+1); j=np.minimum(b.astype(int),Q.shape[1]-2); s=(b-j)[None,:,None]; return Q[:,j]*(1-s)+Q[:,j+1]*s
_o=slice(120,None); BP=np.vstack([fein(q[_o]).reshape(-1,3) for q in (Xv,Xh)]); BN=un(np.vstack([fein(q[_o]).reshape(-1,3) for q in (nv,nh)])); kb=KD(BP)
kv=KD(fein(Xv[_o]).reshape(-1,3)[:,[0,2]]); yv=fein(Xv[_o]).reshape(-1,3)[:,1]
def ytief(x,z): d,i=kv.query(np.stack([x,z],-1),k=6); w=1/(d+1e-3)**2; return (yv[i]*w).sum(-1)/w.sum(-1)
# ---- Halsnaht als offene Schleife: vorn links -> hinten -> vorn rechts
xl,xr=(Zf([(509,0)])[0,0]-X0)/K,(Zf([(642,0)])[0,0]-X0)/K; iL=np.where(seam[:nf,0]<=xl)[0].max(); iR=np.where(seam[:nf,0]>=xr)[0].min()
id_=np.r_[np.arange(iL,-1,-1),np.arange(n-1,nf-1,-1),np.arange(nf-1,iR-1,-1)]; S0=seam[id_]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S0,axis=0),axis=1))]; lL=l[iL]; lR=l[len(id_)-1-(nf-1-iR)]
MV,MH,NB=44,74,26; r=np.r_[np.linspace(0,lL,MV)[:-1],np.linspace(lL,lR,MH),np.linspace(lR,l[-1],MV)[1:]]; S=np.stack([np.interp(r,l,S0[:,k]) for k in range(3)],1); M=len(S); aL,aR=MV-1,MV+MH-2; S=np.stack([g1(S[:,k],1.2,mode='nearest') for k in range(3)],1)
T=un(np.gradient(S,axis=0)); T[:,2]=0; T=un(T); NO=np.stack([T[:,1],-T[:,0],0*T[:,0]],1); c0=S[[aL,aR]].mean(0); NO*=np.sign(((S[(aL+aR)//2]-c0)*NO[(aL+aR)//2]).sum()); NO=un(np.stack([g1(NO[:,k],3,mode='nearest') for k in range(3)],1))
# ---- Blatt vorn: vier gemessene Ränder, Fläche dazwischen (Coons), Tiefe folgt der Brust
SEI={'L':dict(F=[(497,205.5),(475,177),(460,150),(446,122),(438.5,97),(434,75),(433,62),(434.5,53)],O=[(409,260),(395,225),(385,190),(379,157),(380,135),(386.5,117.5)],E=[(497,205.5),(491,205),(484,206.5),(475,215),(465,227),(450,241),(432,251),(409,260)],R=[(434.5,53),(426,58),(419,67),(414,77),(404,94),(395,106),(386.5,117.5)],k=(0,aL,1)),
     'R':dict(F=[(643,191.5),(660,165),(675,135),(686,102),(691,75),(692,62),(690.5,53)],O=[(726.5,256.5),(735,235),(745,200),(750,167),(751,142),(748.5,127),(743,117)],E=[(643,191.5),(640.8,201),(642,207.5),(650,210),(663,221.5),(677,234),(700,246),(726.5,256.5)],R=[(690.5,53),(700,57),(708,70),(716,82),(725,94),(734,106),(743,117)],k=(M-1,aR,-1))}
L=np.zeros((M,NB,3)); PH=np.zeros((M,NB,2)); WF=np.zeros(M); b=np.linspace(0,1,NB); b_=b[None,:,None]; hF=np.zeros(M)
for sd,q in SEI.items():
    k0,k1,st=q['k']; id2=np.arange(k0,k1+st,st); a=np.linspace(0,1,len(id2)); Fk,Ok,Ek,Rk=[kurve(Zf(q[z])) for z in 'FOER']; A=a[:,None,None]
    G=(1-b_)*Fk(a)[:,None]+b_*Ok(a)[:,None]+(1-A)*Ek(b)[None]+A*Rk(b)[None]-((1-A)*(1-b_)*Fk(0)+(1-A)*b_*Ok(0)+A*(1-b_)*Fk(1)+A*b_*Ok(1))
    yF=S[id2,1]+0.004*(1-ss(0.35,1.0,a)); zF=welt(Fk(a),yF); yG=ytief(zF[:,0],zF[:,2])-0.0015; yF=yF+np.minimum(yG-yF,0)*(1-ss(.35,.80,a)); yF=g1(yF,3,mode='nearest'); Y=np.repeat(yF[:,None],NB,1)
    for _ in range(4):
        W=welt(G,Y); yb=ytief(W[...,0],W[...,2])-0.0045-0.007*(1-b[None])**1.2-0.0030*(1-A[...,0])*b[None]**3; yb=np.where(A[...,0]>.999,yb,yb); w=np.sin(np.clip(b[None]*(3.2-1.9*ss(.2,.9,A[...,0])),0,1)*np.pi/2); Y=yF[:,None]*(1-w)+yb*w
        Y=Y*(1-ss(.72,1,A[...,0]))+ (S[id2[-1],1]-0.002+0*Y)*ss(.72,1,A[...,0])
    for _ in range(3):   # vorn nur nach vorn ausweichen: gerade Blattfläche ohne Dellen
        W=welt(G,Y); e_=np.minimum(ytief(W[...,0],W[...,2])-(0.0025+0.0045*(1-b[None])*ss(0,.12,b)[None])-Y,0)*(1-ss(.55,.85,A[...,0])); e_[:,0]=0; e_=np.minimum(e_,gf(e_,(2.5,2.0),mode='nearest')); e_[:,0]=0; Y=Y+e_
    Ys=gf(Y,(2.0,1.5),mode='nearest'); Y=Y+(Ys-Y)*ss(0,.1,b)[None]
    W=welt(G,Y); L[id2]=W; PH[id2]=G; WF[id2]=1-ss(.62,.95,a)
# ---- Blatt hinten: Bogen über den Steg, liegt auf dem Rücken auf
RL,RR=L[aL].copy(),L[aR].copy(); t=np.linspace(0,1,MH); m=np.sin(np.pi*t)**0.75; UP=np.array([0,0,1.])
hb=E('PO_HB',0.0615); hs=0.5*((RL[0]-S[aL])[2]+(RR[0]-S[aR])[2]); sh=slice(aL,aR+1); h_=hs+(hb-0.001-hs)*m+0.0066*np.sin(np.pi*t)**1.5; F_=S[sh]+UP*h_[:,None]-NO[sh]*0.004; aus=0.030+(0.000-0.030)*m**.7; run=0.013+(0.017-0.013)*m; O_=S[sh]+NO[sh]*aus[:,None]-UP*run[:,None]
C1=F_+NO[sh]*(0.010+0.001*m)[:,None]+UP*0.003; C2=O_+UP*(0.020+0.010*m)[:,None]-NO[sh]*0.001; t3=b[None,:,None]; Bz=(1-t3)**3*F_[:,None]+3*(1-t3)**2*t3*C1[:,None]+3*(1-t3)*t3**2*C2[:,None]+t3**3*O_[:,None]
wl=np.exp(-(t/0.16)**2)[:,None,None]; L[sh]=Bz+(RL-Bz[0])[None]*wl+(RR-Bz[-1])[None]*wl[::-1]
def glatt(Q,s,ends): 
    G=np.stack([g1(Q[...,k],s,axis=0,mode='nearest') for k in range(3)],-1); w=np.minimum(1,np.minimum(np.arange(M),np.arange(M)[::-1])/6.)[:,None,None] if ends else 1; return Q+(G-Q)*w
_mi=np.exp(-((np.arange(M)-aL)/9.)**2)+np.exp(-((np.arange(M)-aR)/9.)**2); G=glatt(L,4,False); L=L+(G-L)*np.clip(_mi,0,1)[:,None,None]
_vo=np.zeros(M); _vo[:aL]=1; _vo[aR+1:]=1; _vo=g1(_vo,5)[:,None]; _t=np.arange(M); _hi=np.maximum(ss(.45,.8,_t/aL)*(_t<=aL),0)+np.maximum(ss(.45,.8,(M-1-_t)/(M-1-aR))*(_t>=aR),0); _hi[aL:aR+1]=1; _hi=_hi[:,None]; GW=_vo*ss(.06,.2,b)[None]*_hi
def raus(Q,c):   # Blatt bleibt überall über dem Stoff
    tot=0
    for it in range(6):
        d,i=kb.query(Q,k=8); w=1/(d+1e-3)**2; w/=w.sum(-1,keepdims=True); p=(BP[i]*w[...,None]).sum(-2); nn=un((BN[i]*w[...,None]).sum(-2)); h=((Q-p)*nn).sum(-1); e=np.maximum(c-h,0)*(1-ss(.015,.030,np.sqrt(np.maximum(((Q-p)**2).sum(-1)-h*h,0))))*GW; tot=max(tot,e.max()); e=np.maximum(e,gf(e,(1.5,1.0),mode='nearest')); Q=Q+nn*e[...,None]
    return Q,tot
def hinten(Q,c=0.0027):   # Rücken: je Spalte ein Betrag, längs geglättet, damit das Blatt ruhig aufliegt
    e_=np.zeros(M)
    for it in range(5):
        P_=Q[:,-6:]+NO[:,None]*e_[:,None,None]*np.linspace(.85,1,6)[None,:,None]; d,i=kb.query(P_,k=6); w=1/(d+1e-3)**2; w/=w.sum(-1,keepdims=True); p=(BP[i]*w[...,None]).sum(-2); nn=un((BN[i]*w[...,None]).sum(-2)); h=((P_-p)*nn).sum(-1); e_+=np.maximum(c-h,0).max(1)*(1-_vo[:,0])
    e2=g1(np.maximum(e_,0),7); e2=np.maximum(e2,0)+np.maximum(e_-e2,0).max()*.15*(1-_vo[:,0]); print('hinten nach außen mm',(e2[aL:aR:9]*1e3).round(1)); return Q+NO[:,None]*(e2*(1-_vo[:,0]))[:,None,None]*ss(.15,1,b)[None,:,None]
L=hinten(L)
cl=(0.0032+0.006*(1-b)**1.5)[None]*np.ones((M,1)); cl[:, :5]=0; L,e=raus(L,cl); L=glatt(L,1.0,True); L,e2=raus(L,cl); print('Kragen über Stoff mm',round(e*1e3,1),round(e2*1e3,1))
def nrm(Q): d=np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0)); d=un(d); s=np.sign((d[aL+MH//2,NB//2]*NO[aL+MH//2]).sum()); return un(np.stack([gf(d[...,k]*s,(1,1),mode='nearest') for k in range(3)],-1))
nL=nrm(L); TH=E('PO_DICK',0.0022)
U=L-nL*TH; U[:,0]=L[:,0]-NO*0.0030-UP*0.0008
# leichte Wölbung der Kante: Ober- und Unterseite laufen am Rand zusammen
rand=lambda A_,B_: np.stack([A_,A_*.72+B_*.28,A_*.28+B_*.72,B_],1)
mitte=lambda A_,B_,nn: (lambda R: (R.__setitem__((slice(None),1),R[:,1]+nn*0.0006),R.__setitem__((slice(None),2),R[:,2]+nn*0.0006),R)[2])(rand(A_,B_))
ra=un(L[:,-1]-L[:,-2]); R1=mitte(L[:,-1],U[:,-1],ra); e0=un(L[0]-L[1]); e1=un(L[-1]-L[-2]); R2=mitte(L[0],U[0],e0); R3=mitte(L[-1],U[-1],e1)
# ---- Steg innen: Naht -> Umbruch, oben rund in das Blatt
_en=ss(0,14,np.minimum(np.arange(M),np.arange(M)[::-1]))[:,None]; Si=S-NO*(0.0032+0.0038*_en)-UP*(0.0008+0.0082*_en); Fo=L[:,0]; Fi=Fo-NO*0.0046-UP*0.0012; j=np.linspace(0,1,10)[None,:,None]; ST=Si[:,None]*(1-j)+Fi[:,None]*j-NO[:,None]*0.0022*np.sin(np.pi*j); top=0.5*(Fo+Fi)+UP*0.0016; ST=np.concatenate([ST,(Fi*.35+top*.65+UP*.0002)[:,None],top[:,None],(Fo*.4+top*.6+UP*.0002)[:,None],Fo[:,None]],1)
Sa=S-NO*(0.0009+0.0009*_en)-UP*(0.0006+0.0024*_en); SO=Sa[:,None]*(1-j)+(Fi+NO*0.0020-UP*0.001)[:,None]*j-NO[:,None]*0.0012*np.sin(np.pi*j)    # Außenseite des Stegs, unter dem Blatt
K1=mitte(ST[0,:10],SO[0],un(S[0]-S[1])); K2=mitte(ST[-1,:10],SO[-1],un(S[-1]-S[-2]))
# ---- Knopfleiste: 1,6 mm aufliegender Streifen mit dem Fotobild des Rumpfs
Pv=N.F['rumpf_v_Ph']; rr=np.arange(100,len(Pv)); q=Pv[rr].reshape(-1,2); z=np.c_[Xv[rr].reshape(-1,3),nv[rr].reshape(-1,3),N.UVN['rumpf_v'][rr].reshape(-1,2)]
ry=np.r_[np.linspace(296,421.6,58),423.2,424.4]; _xl=np.interp(ry,[292,305,320,345,375,424.4],[556.5,550.6,545.6,540.4,537,535.4]); _xr=590.; _u=np.r_[0,.006,.018,np.linspace(.045,.955,18),.982,.994,1]; rx=_u; GY=np.repeat(ry[:,None],len(_u),1); GX=_xl[:,None]*(1-_u[None])+_xr*_u[None]; Q=Zf(np.c_[GX.ravel(),GY.ravel()]); V=griddata(q,z,Q,method='linear').reshape(len(ry),len(rx),-1); assert np.isfinite(V).all()
hh=E('PO_LEI',0.0014)*ss(296,316,ry)[:,None]*np.ones((1,len(rx))); ho=np.ones(len(rx)); ho[[0,-1]]=0.0; ho[[1,-2]]=.62; ho[[2,-3]]=.93; ho*=1-.8*ss(.55,.97,_u); hv=np.ones(len(ry)); hv[-1]=0; hv[-2]=.62; hh=hh*ho[None]*hv[:,None]-0.0003*(1-np.minimum(ho[None],hv[:,None])); LE=V[...,:3]+un(V[...,3:6])*hh[...,None]; LU=V[...,6:8]
# ---- Knöpfe
kn=[]; prof=np.array([(0,.0016),(.30,.0016),(.42,.0018),(.54,.0026),(.72,.0030),(.88,.0027),(.97,.0018),(1,.0008),(.96,.0000)])
for px,py in ((567,313.6),(496,231)):
    v=griddata(q,z,Zf([(px,py)]),method='linear')[0]; nn=un(v[3:6]); ob=v[:3]+nn*(E('PO_LEI',0.0014)*ss(296,316,py)*(px>535)+0.0004); e1_=un(np.cross([0,0,1.],nn)); e2_=np.cross(nn,e1_); Rk_=E('PO_KN',0.0070) if px>535 else E('PO_KN2',0.0062); an=np.linspace(0,2*np.pi,33)[:-1]
    kn.append((ob[None,None]+(np.cos(an)[:,None,None]*e1_+np.sin(an)[:,None,None]*e2_)*(prof[:,0]*Rk_)[None,:,None]+nn*prof[None,:,1:2]*.72,np.array([ob+nn*(.0016*.72+.0001)+(e1_*sx+e2_*sy)*Rk_*.21 for sx in (-1,1) for sy in (-1,1)]),nn,e1_,e2_,Rk_))
# ---- Kragenkarte: Blatt oben, Steg darunter, Unterseite; u nach Bogenlänge
def bog(Q): return np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2).mean(0))]
um=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L[:,NB//2],axis=0),axis=1))]; TW,THo=2048,1024; pp=(TW-40)/um[-1]; hoeh=[]; y=16; UVK={}
for k_,Q_ in (('L',L),('U',U),('ST',ST),('SO',SO)): v_=bog(Q_)*pp; UVK[k_]=np.stack(np.broadcast_arrays((20+um[:,None]*pp)/TW,(y+v_[None])/THo),-1); hoeh.append((k_,y,y+v_[-1])); y+=v_[-1]+24
print('Karte',hoeh,'px je m',round(pp)); assert y<THo
np.savez('polo.npz',L=L,U=U,ST=ST,SO=SO,R1=R1,R2=R2,R3=R3,K1=K1,K2=K2,LE=LE,LU=LU,PH=PH,WF=WF,um=um,aL=aL,aR=aR,TW=TW,TH=THo,pp=pp,kante=np.vstack([L[0],L[:,-1],L[-1,::-1]]),nL=nL,kn=np.array([k[0] for k in kn]),loch=np.array([k[1] for k in kn]),kna=np.array([np.stack([k[2],k[3],k[4]]) for k in kn]),kr=np.array([k[5] for k in kn]),**{'uv_'+k:v for k,v in UVK.items()})
print('Blatt Länge vorn cm',round(np.linalg.norm(L[0,-1]-L[0,0])*100,1),'hinten Höhe',round(hb*100,1),'z max',L[...,2].max().round(3))
