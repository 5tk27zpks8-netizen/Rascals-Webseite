# Textur aus den Katalogfotos: jedes Texel kennt seine Fotolage. Druck entfernt (kommt als Decal), Ränder geschützt, Korn ergänzt.
import numpy as np, cv2, os, json
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt as edt
import netz as N
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
E_=E=lambda k,d: float(os.environ.get(k,d)); W,H=N.ATW,N.ATH; rng=np.random.default_rng(4)
FLACH=E('TEE_FLACH',0.55); HELL=E('TEE_HELL',1.0)
def stoffkorn(P,h,w,seed):   # gleiche Körnung wie die Probe, ohne Wiederholung und Spiegelachsen
    from scipy.signal import fftconvolve
    P=P-P.mean((0,1)); z=np.random.default_rng(seed).normal(0,1,(h+P.shape[0]-1,w+P.shape[1]-1)).astype(np.float32); wi=np.outer(np.hanning(P.shape[0]),np.hanning(P.shape[1]))
    o=np.stack([fftconvolve(z,P[...,k]*wi,mode='valid') for k in range(3)],-1); return (o/o.std((0,1))*np.minimum(P.std((0,1)),1e9)).astype(np.float32)
def foto(n):   # Druck ist schon herausgenommen (rueckfoto.py); Rand: nach innen gelegene Pixel
    F=np.array(Image.open({'front':'front_leer','back':'back_leer'}[n]+'.png').convert('RGB')).astype(np.float32); a=np.array(Image.open(n+'_rgba.png').split()[-1])>127
    good=cv2.erode(a.astype(np.uint8),cv2.getStructuringElement(2,(5,5)))>0; ix=edt(~good,return_distances=False,return_indices=True); return F[ix[0],ix[1]],a,None
# Rohbilder 2-fach vergrößert und leicht geschärft
def gross(F): G=cv2.resize(F,(2*F.shape[1],2*F.shape[0]),interpolation=cv2.INTER_CUBIC); return np.clip(G+(G-cv2.GaussianBlur(G,(0,0),1.6))*0.32,0,255)
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
PH={}
for n in ('front','back'):
    F,a,pm=foto(n); l=lin(F); Y=l.mean(-1); aa=a.astype(np.float32); med=np.median(Y[a])
    g=gaussian_filter(Y*aa,38)/np.maximum(gaussian_filter(aa,38),1e-3)   # breite Lichtverteilung: teilweise herausrechnen, weil das Modell selbst beleuchtet wird
    k=(med/np.maximum(g,1e-4))**FLACH; k=np.clip(k,0.6,1.8); Y2=Y*k
    dk=ss(0.10,0.55,Y2/med); f=(k*(1+(1-dk)*0.9))[...,None]      # tiefe Fotoschatten anheben
    PH[n]=np.log(np.maximum(gross(srgb(np.clip(l*f,0,1))),1)); print(n,'Median lin %.4f'%med)
def _hp(n,y0,y1,x0,x1): A=np.log(np.maximum(np.array(Image.open(n+'_leer.png').convert('RGB')).astype(np.float32)[y0:y1,x0:x1],3)); return gewebe.hoch(A,9)
import gewebe
QUP=[_hp('front',480,900,330,740),_hp('back',500,900,340,730),_hp('front',240,470,330,740)]
def raster(uv,vals):   # uv (n,m,2) 0..1, vals (n,m,k): Gitter in Texel (bilinear je Dreieck)
    n,m=uv.shape[:2]; out=np.zeros((H,W,vals.shape[-1]),np.float32); hit=np.zeros((H,W),bool); q=np.c_[uv[...,0].ravel()*W-0.5,uv[...,1].ravel()*H-0.5]; v=vals.reshape(-1,vals.shape[-1])
    i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    for t in T:
        p=q[t]; x0,y0=np.floor(p.min(0)-0.01).astype(int); x1,y1=np.ceil(p.max(0)+0.01).astype(int); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; k=(b>=-0.02)&(c>=-0.02)&(b+c<=1.02)&(X>=0)&(Y>=0)&(X<W)&(Y<H)
        if k.any(): B,C=b[k][:,None],c[k][:,None]; out[Y[k],X[k]]=v[t[0]]*(1-B-C)+v[t[1]]*B+v[t[2]]*C; hit[Y[k],X[k]]=True
    return out,hit
TEX=np.zeros((H,W,3),np.float32); INS=np.zeros((H,W),np.int8); POS=np.zeros((H,W,3),np.float32); NOR=np.zeros((H,W,3),np.float32); NAHT=np.zeros((H,W,3),np.float32)
STR=np.ones((H,W),np.float32); T2=np.zeros((H,W,3),np.float32); QB=np.full((H,W),9.,np.float32); DS=np.full((H,W),9.,np.float32); DA=np.full((H,W),9.,np.float32); DH=np.full((H,W),9.,np.float32); DT=np.full((H,W),9.,np.float32)
spie=lambda a_,lo,hi: lo+np.abs(np.mod(a_-lo+(hi-lo),2*(hi-lo))-(hi-lo))   # am guten Bereich gespiegelt weiterlaufen
bog=lambda A,ax: np.concatenate([np.zeros((1,A.shape[1])) if ax==0 else np.zeros((A.shape[0],1)),np.cumsum(np.linalg.norm(np.diff(A,axis=ax),axis=2),axis=ax)],ax)
from scipy.spatial import cKDTree
def hol(n,y_,x_): return np.stack([map_coordinates(PH[n][...,c],[y_*2+0.5,x_*2+0.5],order=1,mode='nearest') for c in range(3)],-1)
for k,t in enumerate(N.T):
    Ph=N.F[t+'_Ph'].copy(); n='front' if N.SG[t]<0 else 'back'; X=N.X[t]; NS=N.NS; nr,nc=X.shape[:2]; lang,hoch=bog(X,1),bog(X,0); R_=np.arange(NS-1,nr)
    for c0,r_ in ((0,1),(-1,-1)):   # Armlochkante: 1,6 px nach innen, sonst greift das Foto in den dunklen Innenraum
        ri=np.sign(Ph[NS+20,nc//2,0]-Ph[NS+20,c0,0]); e=np.abs(Ph[R_][...,0]-Ph[R_,c0,0][:,None]); Ph[R_,:,0]+=ri*1.6*np.exp(-(e/5.)**2)*np.minimum((nr-1-R_)/8.,1)[:,None]
    sx=np.linalg.norm(np.gradient(X,axis=1),axis=2)/np.maximum(np.linalg.norm(np.gradient(Ph,axis=1),axis=2),1e-3)*870; sy=np.linalg.norm(np.gradient(X,axis=0),axis=2)/np.maximum(np.linalg.norm(np.gradient(Ph,axis=0),axis=2),1e-3)*870; st=np.maximum(sx,sy)
    e_=np.minimum(lang,lang[:,-1:]-lang); dS=np.where(np.arange(nr)[:,None]<NS,e_,9.); dT=np.where((N.u<=0.301)|(N.u>=0.699),hoch[-1]-hoch,9.)
    # Saum: Streifen aus dem ungestreckten Mittelteil des Fotos läuft um die Seiten weiter
    P2=Ph.copy(); g0=np.median([lang[r][np.argmax(sx[r]<1.30)] for r in range(4)]); g1=np.median([lang[r][nc-1-np.argmax(sx[r][::-1]<1.30)] for r in range(4)])
    for r in np.where(hoch.mean(1)<0.07)[0]: q_=spie(lang[r],g0+0.004,g1-0.004); P2[r]=np.stack([np.interp(q_,lang[r],Ph[r,:,j]) for j in (0,1)],1)
    m_=hoch.mean(1); rz=np.arange(0,0.056,0.0004); P2_=P2.copy()   # Stichlinie des Saums an beiden Seitennähten auf 26 mm legen
    for sd in (0,1):
        jj=np.where((e_[2]<0.06)&((np.arange(nc)<nc//2)==(sd==0)))[0]; pz=np.stack([[np.interp(rz,m_,P2_[:,j,c_]) for j in jj] for c_ in (0,1)],-1); pr_=hol(n,pz[...,1],pz[...,0]).mean((0,2)); hp_=pr_-np.convolve(np.pad(pr_,15,mode='edge'),np.ones(31)/31,'valid'); q0=(rz>0.018)&(rz<0.034); zst=rz[q0][np.argmax(hp_[q0])]; print(t,'Saumstich Seite',sd,'mm',round(zst*1e3,1)); dv=zst-0.026
        for j in jj: f_=dv*(1-ss(0.03,0.06,e_[2,j])); P2[:,j]=np.where((m_<0.05)[:,None],np.stack([np.interp(np.maximum(m_+f_*np.clip(m_/0.018,0,1),0),m_,P2_[:,j,c_]) for c_ in (0,1)],-1),P2_[:,j])
    # Armlochblende: genauso entlang der Kante
    dA=np.full((nr,nc),9.); 
    for c0 in (0,-1):
        E=X[R_,c0]; fe=np.linspace(0,1,8)[:,None]; Ef=np.vstack([a_*(1-fe)+b_*fe for a_,b_ in zip(E[:-1],E[1:])]); dd,ii=cKDTree(Ef).query(X); s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Ef,axis=0),axis=1))][ii]; m=(dd<0.05)&(dd<dA); dA=np.where(m,dd,dA)
        # gute Strecke: Foto entlang der Kante nicht gestreckt und keine Endzone
        ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(E,axis=0),axis=1))]; ph=Ph[R_,c0]; loc=ar[-1]; gut=(ar>0.10*loc)&(ar<0.86*loc)&(np.maximum(sx,sy)[R_][:,[3 if c0==0 else -4]].ravel()<1.55); lo,hi=ar[gut].min(),ar[gut].max(); print(t,'Blende Länge',round(float(loc),3),'gute Strecke',round(float(lo),3),round(float(hi),3))
        # Fotolage je (s,d): Kante + Richtung nach innen im Foto, d über die örtliche Streckung quer
        T_=np.gradient(gaussian_filter(ph,(3,0),mode='nearest'),axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); nn=np.stack([-T_[:,1],T_[:,0]],1); nn*=np.sign((Ph[NS+20,nc//2]-ph[20])@nn[20])
        q_=spie(s_,lo+0.003,hi-0.003); px=np.stack([np.interp(q_,ar,ph[:,j]) for j in (0,1)],-1)+np.stack([np.interp(q_,ar,nn[:,j]) for j in (0,1)],-1)*(dd*870*E_('TEE_BL',0.93))[...,None]
        P2=np.where((m&(dd<0.05))[...,None],px,P2)
    dA2=np.where(dA<8,dA,9.)
    o,h=raster(N.UVN[t],np.dstack([Ph,X,st,hoch,dS,dT,dA2,P2,N.norm(X,N.SG[t])])); q=o[h]
    TEX[h]=hol(n,q[:,1],q[:,0]); T2[h]=hol(n,q[:,11],q[:,10]); INS[h]=k+1; POS[h]=q[:,2:5]; STR[h]=q[:,5]; DH[h]=q[:,6]; DS[h]=q[:,7]; DT[h]=q[:,8]; DA[h]=q[:,9]; NOR[h]=q[:,12:15]
kr=N.KR; kp=N.F['kragen_ph']; nk,mk=kr.shape[:2]; kp=kp.copy(); sl0=N._l
for a0,a1,vz in ((0,N.nf-1,0),(N.nf-1,nk,1)):
    idx=np.arange(a0,a1+1)%nk; q_=sl0[a0:a1+1]-sl0[a0]; Lg=q_[-1]; g=0.085 if vz==0 else 0.075; a_=np.where(q_<g,2*g-q_,np.where(q_>Lg-g,2*(Lg-g)-q_,q_)); alt=kp[idx].copy()
    if vz==1: alt[0]=alt[1]; alt[-1]=alt[-2]
    neu_=np.stack([[np.interp(a_,q_,alt[:,m_,k_]) for k_ in range(2)] for m_ in range(mk)],0).transpose(2,0,1); W_=idx if vz==0 else idx[1:-1]; kp[W_,:,:2]=neu_ if vz==0 else neu_[1:-1]
kp2=np.concatenate([kp,kp[:1]]); fl=kp2[...,2:3]; kr2=np.concatenate([kr,kr[:1]]); prof=N.F['prof'][:,0]; pj=np.broadcast_to(np.arange(mk)[None,:,None],(nk+1,mk,1)); si=np.broadcast_to(N._l[:,None,None],(nk+1,mk,1))
_a=np.arange(nk+1); _j=np.minimum(np.minimum(_a,nk-_a),np.abs(_a-(N.nf-1))); _e=np.minimum(np.minimum(N._l,N._l[-1]-N._l),np.abs(N._l-N._l[N.nf-1])); kw1=1-ss(0.070,0.115,_e)   # Stoß vorn/hinten am Kragen
_d0=np.roll(kr,-1,0)-np.roll(kr,1,0); _kn=np.cross(_d0,np.gradient(kr,axis=1)); _kn/=np.linalg.norm(_kn,axis=2,keepdims=True)+1e-9; _kn=np.concatenate([_kn,_kn[:1]])
o,h=raster(N.KUV,np.dstack([kp2[...,:2],fl,pj,si,np.broadcast_to(prof[None,:,None],(nk+1,mk,1)),np.broadcast_to(kw1[:,None,None],(nk+1,mk,1)),kr2,_kn])); q=o[h]; POS[h]=q[:,7:10]; NOR[h]=q[:,10:13]
s=np.zeros((h.sum(),3),np.float32); vorn=1-ss(0.02,0.98,q[:,2]); 
for n,w in (('front',vorn),('back',1-vorn)):
    s+=w[:,None]*np.stack([map_coordinates(PH[n][...,c],[q[:,1]*2+0.5,q[:,0]*2+0.5],order=1,mode='nearest') for c in range(3)],-1)
base=np.log(np.maximum(np.median(np.exp(TEX[INS==1]),0),1)); innen=ss(9.3,10.6,q[:,3]); rip=0.15*np.clip(np.sin(q[:,4]*2*np.pi/0.0029)+0.25*np.sin(q[:,4]*2*np.pi/0.031),-1.2,1.2)*ss(0.10,0.18,q[:,5])*(1-ss(9.3,10.6,q[:,3])*0.3)
s=s*(1-innen[:,None])+(base+0.16)*innen[:,None]+(rip*(0.65+0.35*innen))[:,None]; TEX[h]=s; INS[h]=7; sl_=q[:,4]; NAHT[h]=0
kn=0.75*(0.55+0.45*np.sin(sl_*2*np.pi/0.0044))*np.exp(-0.5*((q[:,5]-0.075)/0.036)**2)-0.45*np.exp(-0.5*((q[:,5]-0.0)/0.028)**2)-0.18*np.exp(-0.5*((q[:,5]-0.17)/0.04)**2); KN=np.zeros((H,W),np.float32); KN[h]=kn+rip*2.0

ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); g=lambda A: A[ix[0],ix[1]]; L,T2,ins,st,PO,NR=g(TEX),g(T2),g(INS),g(STR),g(POS),g(NOR); dh,ds,dt,da=g(DH),g(DS),g(DT),g(DA); med=np.median(L[INS==1],0)
bl=lambda A,s_: cv2.GaussianBlur(A.astype(np.float32),(0,0),s_)
# Stoffbild (Waschung) nahtlos aus freien Flächen
q_=gewebe.quilt(QUP,1500,1500,seed=21).astype(np.float32); _yy,_xx=np.mgrid[0:H,0:W].astype(np.float32); sp=lambda a_,n_=1500: (lambda b_: np.where(b_>n_-1,2*(n_-1)-b_,b_).astype(np.float32))(np.mod(a_,2*(n_-1)))
probe=np.zeros((H,W,3),np.float32)
for _k,(ox,oy) in ((1,(0.05,0.11)),(2,(0.33,0.42))): p_=cv2.remap(q_,sp((_xx/N.PPM+ox)*870),sp((_yy/N.PPM+oy)*870),cv2.INTER_CUBIC); probe=np.where((ins==_k)[...,None],p_,probe)
probe=(probe+(probe-bl(probe,2.6))*0.2)*0.9; probe=np.where((ins==7)[...,None],cv2.remap(q_,sp((_xx/N.PPM+.2)*870),sp((_yy/N.PPM+.7)*870),cv2.INTER_CUBIC),probe)
# Zeichnung statt Foto, wo das Foto gestreckt ist oder an seinem Rand liegt
w=ss(1.25,1.75,st)*(ins<7); w=np.maximum(w,(1-ss(0.012,0.030,ds))*(ins<7)); w=np.maximum(w,(1-ss(0.004,0.016,dt))*(ins<7)); _se=N.F['seam']; _dk=np.minimum(np.linalg.norm(PO-_se[0],axis=-1),np.linalg.norm(PO-_se[int(N.F['nf'])-1],axis=-1)); w=np.maximum(w,(1-ss(0.070,0.105,_dk))*(ins<7)); _dn=cKDTree(N.F['seam']).query(PO[::4,::4],workers=4)[0]; _dn=cv2.resize(_dn.astype(np.float32),(W,H)); w=np.maximum(w,(1-ss(0.006,0.018,_dn))*ss(0.075,0.105,np.abs(PO[...,0]))*(ins<7)); w=bl(w,9)
kw=np.zeros((H,W),np.float32); kw[h]=np.maximum(q[:,6],innen); w=np.where(ins==7,kw,w)[...,None]
ww=(1-w)*(ins[...,None]>0)+1e-3; b=bl(L*ww,44)/bl(ww[...,0],44)[...,None]; b=np.where(np.isfinite(b),b,med); ziel=b*0.6+med*0.4+probe; _km=(ins==7)&(kw<0.05)&(PO[...,1]<0)&(q_vorn>0.5) if 0 else (ins==7)&(kw<0.05); _kb=np.median(L[_km],0); print('Kragen Mitte minus Stoff',(_kb-med).round(3)); ziel=np.where((ins==7)[...,None],_kb+probe*1.2,ziel)
ziel=ziel+KN[...,None]
L=L*(1-w)+ziel*w
# breite Lichtunterschiede am Rand des Fotos ausgleichen (Seiten und Schulter), Modell wird selbst beleuchtet
lo=bl(L.mean(-1),30); rn=(1-ss(0.05,0.16,ds))*(ins<7); L=L+(np.clip(med.mean()-0.05-lo,-0.3,1.5)*0.8*bl(rn,14))[...,None]
# Unterhalb der Saumkante keinen Fotohintergrund: Saumstoff nach unten spiegeln
for t in ('rumpf_v','rumpf_h'):
    u=N.UVN[t][0]; o_=np.argsort(u[:,0]); x_=np.arange(int(np.ceil(u[:,0].min()*W)),int(u[:,0].max()*W)); rh=np.interp(x_,u[o_,0]*W,u[o_,1]*H)+7
    alt=L.copy()
    for r in range(0,int(rh.max())+1):
        k=r<rh; d=np.minimum(rh-r,26); q=np.clip(np.round(rh+d).astype(int),0,H-1); L[r,x_[k]]=alt[q[k],x_[k]]
# Faltenlichter an der Seite weich auslaufen lassen
wf=(1-ss(0.09,0.21,ds))*(ins<7); m1=bl(L,2.2)-bl(L,16); L=L-(np.clip(m1-0.07,0,1)*0.75)*bl(wf,20)[...,None]; mid=bl(L,5)-bl(L,55); L=L-(np.clip(mid,0,1)*0.80*bl(wf,20)[...,None]+np.clip(mid,-1,0)*0.35*bl(wf,20)[...,None])
# lange gerade Lichtlinien an der Flanke (Faltenkanten aus dem Foto) herausrechnen: Mittel entlang der Linie abziehen
_hp=(L-bl(L,14)).mean(-1).astype(np.float32); _bst=np.zeros_like(_hp)
for _g in range(-40,41,4):
    _n=81; _kk=np.zeros((_n,_n),np.float32); _r=np.radians(_g); cv2.line(_kk,(int(round(40-38*np.sin(_r))),int(round(40-38*np.cos(_r)))),(int(round(40+38*np.sin(_r))),int(round(40+38*np.cos(_r)))),1.,1); _kk*=np.hanning(_n)[:,None]; _kk/=_kk.sum(); _a=cv2.filter2D(_hp,-1,_kk); _bst=np.where(np.abs(_a)>np.abs(_bst),_a,_bst)
L=L-(_bst*np.clip((np.abs(_bst)-0.026)/0.016,0,1)*bl((1-ss(0.10,0.20,ds))*(ins<7)*(dh>0.05)*(da>0.03),12))[...,None]
_fk=(1-ss(0.09,0.20,ds))*(ins<7)*(dh>0.04)*(da>0.03); _mt=(ins<7)&(ds>0.24)&(dh>0.06)&(da>0.08)
for _s1,_s2 in ((0.8,4),(4,14)):
    _h=(bl(L,_s1)-bl(L,_s2)); _v=np.sqrt(np.median(bl(_h.mean(-1)**2,30)[_mt])); _l=np.sqrt(bl(_h.mean(-1)**2,40)+1e-8); _gn=np.clip(_v/_l,1,2.2); print('Körnung',_s1,_s2,'Mitte',round(float(_v),4),'Flanke',round(float(np.median(_l[_fk>0.9])),4)); L=L+_h*((_gn-1)*bl(_fk,14))[...,None]
# Seitennaht, Schulternaht
r1=np.where(ins<7,ds,9.); L=L+((-0.30*np.exp(-0.5*(r1/0.0011)**2)+0.13*np.exp(-0.5*((r1-0.0036)/0.0015)**2))*(ins<7)*(dh>0.026))[...,None]
L=L+((-0.36*np.exp(-0.5*(dt/0.0012)**2)+0.14*np.exp(-0.5*((dt-0.0040)/0.0014)**2))*(ins<7)*(da>0.026))[...,None]
# Saum und Armlochblende: echter Fotostreifen, Grundhelligkeit an die Umgebung angeglichen
t2l=bl(T2,34)
for _k in (1,2): m_=(ins==_k)&(dh<0.045)&(ds<0.05); k_=(dh[m_]/0.0005).astype(int); p_=np.bincount(k_,weights=T2.mean(-1)[m_],minlength=90)/np.maximum(np.bincount(k_,minlength=90),1); p_=p_-np.convolve(np.pad(p_,12,mode='edge'),np.ones(25)/25,'valid'); print('Saumstich',_k,'Höhe mm',(30+np.argmax(p_[30:75]))*0.5)
def band(L,d,b0,b1,m):
    wb=((1-ss(b0,b1,d))*m)[...,None]; z=T2-0.9*np.clip(t2l-med,-.6,.6); return L*(1-wb)+z*wb
m_h=(ins<7)&(dh<0.06); m_a=(ins<7)&(da<0.05)
gut=bl(np.maximum(ss(1.15,1.45,st),1-ss(0.02,0.05,ds))*(ins<7),14); gutA=np.maximum(gut,1-ss(0.015,0.05,np.minimum(ds,dt)))
L=band(L,dh,E_('TEE_SB',0.030),0.042,m_h*np.maximum(gut,0)); L=band(L,da,0.030,0.040,m_a*gutA)
fl=bl(np.random.default_rng(9).normal(0,1,(H,W)),7); fl/=fl.std(); L=L+(0.30*np.clip(0.9+0.35*fl,0.2,1.6)*np.exp(-0.5*((np.minimum(dh,da)-0.0009)/0.0011)**2))[...,None]*(ins<7)[...,None]   # ausgewaschene Bruchkante
rng=np.random.default_rng(4); z=rng.normal(0,1,(H,W)).astype(np.float32); f1=bl(z,0.8); f1/=f1.std(); f2=cv2.GaussianBlur(np.roll(z,99,0),(0,0),sigmaX=2.2,sigmaY=3.4); f2/=f2.std()
L=L+(0.022*f1+0.012*f2)[...,None]
lw=bl(L,14); gg=lw.mean(-1,keepdims=True); L=L+(med+(gg-med.mean())-lw)*np.where(ins==7,0.6,0.7)[...,None]
C=np.exp(L); gr=C.mean(-1,keepdims=True); C=gr+(C-gr)*E_('TEE_SAT',0.9); C=srgb(np.clip(lin(np.clip(C,0,255))*HELL,0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('tex.png')
_ci=np.exp(L-0.85*(bl(L,45)-med)); i_=srgb(lin(np.clip(_ci,0,255))*HELL*E_('TEE_INNEN',0.75)); Image.fromarray(np.clip(i_,0,255).astype(np.uint8)[::-1]).resize((W//2,H//2),Image.LANCZOS).save('innen.png')
hh=np.clip(L.mean(-1)-bl(L.mean(-1),5),-0.25,0.25); gx=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,0,1)/8; k=E_('TEE_NRM',1.3); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)[::-1]).save('normal.png')
# Druck: Lage aus dem Foto
J=json.load(open('decal.json')); D={}
for s_,n in [q for q in (('v','front'),('h','back')) if q[1] in J]:
    b=J[n]; P=N.F['rumpf_'+s_+'_Ph']; U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-0.01)&(U<1.01)&(V>-0.01)&(V<1.01); i,j=np.where(m); D['uv_'+s_]=np.dstack([U,V]); D['box_'+s_]=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])])
np.savez('druck.npz',**D)
