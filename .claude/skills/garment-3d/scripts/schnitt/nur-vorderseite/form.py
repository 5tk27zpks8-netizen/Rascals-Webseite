# Oberteil aus Katalogfotos als saubere Schnittform: Konturen und Nähte in Foto-Pixeln, Tiefe durch Aufblasen (Poisson), Vorder- und Rückenteil,
# Ärmel, Kragen. Jeder Punkt kennt seine Lage im Vorder- bzw. Rückenfoto, dadurch sitzt die Fototextur nahtgenau.
import numpy as np, os
from PIL import Image
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
import scipy.sparse as sp, scipy.sparse.linalg as sl, cv2
K=870.; X0=533.; Y0=518.; AL=np.radians(8.)   # px je Meter, Bildmitte, Kameraneigung des Fotos
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def spl(P,n,dens=None):   # Kurve durch Punkte, gleichmäßig nach Länge
    P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; f=PC(L,P,axis=0); return f(np.linspace(0,L[-1],n) if dens is None else dens*L[-1])
class C:   # Kurve mit Parameter 0..1 nach Bogenlänge
    def __init__(s,P): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; s.f=PC(L[k]/L[-1],P[k],axis=0)
    def __call__(s,t): return s.f(np.clip(t,0,1))
def mask(n): a=np.array(Image.open(n+'_rgba.png').split()[-1])>127; return a
def kante(a,y0,y1,s,step=6):   # Außenkontur je Zeile, geglättet
    ys=np.arange(y0,y1+1); x=np.array([np.where(a[y])[0][0 if s<0 else -1] for y in ys],float); s_=float(os.environ.get('TEE_KANTE',10)); q_=min(int(3*s_),len(x)-1); x=gaussian_filter1d(np.pad(x,q_,mode='reflect',reflect_type='odd'),s_)[q_:len(x)+q_]; i=np.unique(np.r_[np.arange(0,len(ys),step),len(ys)-1]); return np.c_[x[i],ys[i]]
af,ab=mask('front'),mask('back')
def unten(a,x0,x1,step=12): xs=np.arange(x0,x1+1); y=gaussian_filter1d(np.array([np.where(a[:,x])[0][-1] for x in xs],float),5,mode='nearest'); i=np.unique(np.r_[np.arange(0,len(xs),step),len(xs)-1]); return np.c_[xs[i],y[i]+1]
def oben(a,x0,x1,step=6): xs=np.arange(x0,x1+1); y=gaussian_filter1d(np.array([np.where(a[:,x])[0][0] for x in xs],float),2,mode='nearest'); i=np.unique(np.r_[np.arange(0,len(xs),step),len(xs)-1]); return np.c_[xs[i],y[i]]
mir=lambda P,c: np.array(P,float)*[-1,1]+[c,0]
# ---- Vorderfoto
F,B={},{}
exec(open('masse.py').read())
# ---- Raster der Schnittteile
co=lambda n: 0.5-0.5*np.cos(np.linspace(0,np.pi,n))
NS,NA,NU,NQ=132,58,150,56     # Zeilen Seite, Zeilen Armloch, Spalten Rumpf, Zeilen Ärmel
tS=np.linspace(0,1,NS)**1.0; tA=co(NA); UN=(0.30,0.70)
u=0.5-0.5*np.cos(np.linspace(0,np.pi,NU)); u=0.65*u+0.35*np.linspace(0,1,NU)
hS=0.845; v=np.r_[tS*hS,hS+(1-hS)*tA[1:]]   # Höhenparameter: Seite dann Armloch
def coons(b,t,l,r,u,v):   # b,t: (nu,2) unten/oben; l,r: (nv,2)
    U=u[None,:,None]; V=v[:,None,None]; return (1-V)*b[None]+V*t[None]+(1-U)*l[:,None]+U*r[:,None]-((1-U)*(1-V)*b[0]+U*(1-V)*b[-1]+(1-U)*V*t[0]+U*V*t[-1])
def rumpf(Q):
    L=np.vstack([C(Q['sideL'])(tS),C(Q['armL'])(tA)[1:]]); R=np.vstack([C(Q['sideR'])(tS),C(Q['armR'])(tA)[1:]])
    a,b=UN; T=np.where((u<a)[:,None],C(Q['shL'])(u/a),np.where((u>b)[:,None],C(Q['shR'])((u-b)/(1-b)),C(Q['neck'])((u-a)/(b-a))))
    return coons(C(Q['hem'])(u),T,L,R,u,v)
def aermel(Q,s):   # Zeilen q: Armloch -> Saum; Spalten p: Schulter (außen) -> Achsel (innen)
    p=1-tA[::-1]; arm=C(Q['arm'+s])(1-p); cuf=C(Q['cuf'+s])(p); q=np.linspace(0,1,NQ)
    sd=np.array(Q['side'+s]); i=np.argmin(np.hypot(*(sd-np.array(Q['cuf'+s])[-1]).T)); inn=C(sd[i:][::-1])(q); out=C(Q['out'+s])(q); inn=inn.copy(); inn[:,0]+=(1 if s=='L' else -1)*3.0*ss(0.03,0.2,q)
    return coons(arm,cuf,out,inn,p,q)
# ---- Aufblasen: sqrt der Poisson-Lösung, 0 an Seiten/Schulter/Ärmelkanten, frei an Öffnungen
def poly(L): return np.vstack(L)
def feld(Q,Qn,c0):
    r=0.5; H=520; W=int(1100*r); m=np.zeros((H,W),np.uint8)
    d=lambda k,n=80: C(Q[k])(np.linspace(0,1,n))
    nk=C(Qn)(np.linspace(0,1,120))
    um=np.vstack([d('hem'),d('sideR',160),d('armR')*0+d('armR')[0]])   # nur zur Lesbarkeit
    body=np.vstack([d('hem'),d('sideR',200),d('armR'),d('shR')[::-1],nk[::-1],d('shL')[::-1],d('armL')[::-1],d('sideL',200)[::-1]])
    def arm(s):
        sd=np.array(Q['side'+s]); i=np.argmin(np.hypot(*(sd-np.array(Q['cuf'+s])[-1]).T)); return np.vstack([d('arm'+s)[::-1],C(sd[i:][::-1])(np.linspace(0,1,80)),d('cuf'+s)[::-1],d('out'+s)[::-1]])
    lab=np.zeros((H,W),np.int32); f=lambda P,k: cv2.fillPoly(lab,[np.round((P*r)*16).astype(np.int32)],k,shift=4)
    f(arm('L'),2); f(arm('R'),3); f(body,1)
    # Verlängerung über die Öffnungen hinaus = freier Rand (Neumann): Nachbarn außerhalb werden einfach weggelassen, wenn sie an einer Öffnung liegen
    op=np.zeros((H,W),np.uint8)
    for P in (d('hem'),d('cufL'),d('cufR'),nk): cv2.polylines(op,[np.round(P*r*16).astype(np.int32)],False,1,thickness=5,shift=4)
    # Ecken der Öffnungen bleiben fest
    idx=-np.ones((H,W),int); ys,xs=np.where(lab>0); idx[ys,xs]=np.arange(len(ys)); n=len(ys); rows=[];cols=[];vals=[]; dg=np.zeros(n)
    yA=Q['AL'][1]*r if 'AL' in Q else Q['armL'][0][1]*r
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        a,b=np.clip(ys+dy,0,H-1),np.clip(xs+dx,0,W-1); j=idx[a,b]; same=(j>=0)&((lab[a,b]==lab[ys,xs])|(ys<yA)); free=(j<0)&(op[a,b]>0)
        i=np.arange(n)[same]; rows.append(i); cols.append(j[same]); vals.append(-np.ones(len(i))); dg+=np.where(free,0,1)
    A=sp.csr_matrix((np.r_[np.concatenate(vals),dg],(np.r_[np.concatenate(rows),np.arange(n)],np.r_[np.concatenate(cols),np.arange(n)])),shape=(n,n))
    x=sl.spsolve(A.tocsc(),np.ones(n)); G=np.zeros((H,W)); G[ys,xs]=x/r/r
    from scipy.ndimage import distance_transform_edt as edt
    ix=edt(lab==0,return_distances=False,return_indices=True); near=cv2.dilate(op,np.ones((9,9),np.uint8))>0; G=np.where((lab==0)&near,G[ix[0],ix[1]],G); return G,lab,r
Fb=dict(F); 
# Rückenteil: gleiche Außenform wie vorn, eigener Halsausschnitt (gespiegelt: Bild rechts im Rückenfoto = links im Vorderbild)
nb=np.array(B['neck'])[::-1]*[-1,1]+[c,-2.0]; nb[0]=F['NL']; nb[-1]=F['NR']
Fb['neck']=nb
Gf,labf,r=feld(F,F['neck'],0); Gb,labb,_=feld(Fb,Fb['neck'],0)
def tiefe(G,P,kb,ks,s):
    x=map_coordinates(G,[P[...,1]*r-0.25,P[...,0]*r-0.25],order=1,mode='nearest'); d=np.sqrt(np.maximum(2*x,0))/K
    a=np.abs(P[...,0]-X0); k=kb+(ks-kb)*ss(*TA,a)*(1-ss(*TY,P[...,1])); k=k*(1-0.30*(1-ss(90,330,P[...,1]))*(1-ss(150,280,a)))
    return d*k
# ---- Falten aus dem Foto (Bandpass der Helligkeit ohne Druck)
def falten(n):
    I=np.array(Image.open(n+'.png').convert('RGB')).astype(np.float32).mean(-1); a=mask(n); pm=cv2.dilate((np.load('printmask_'+n+'.npy')>0.5).astype(np.uint8),np.ones((19,19)))>0; w=(cv2.erode(a.astype(np.uint8),np.ones((5,5)))>0)&~pm; w=w.astype(np.float32)
    g=lambda q: gaussian_filter(I*w,q)/np.maximum(gaussian_filter(w,q),1e-3); b=(g(5.5)-g(26))/(g(26)+4); b*=np.clip(gaussian_filter(w,6)*1.6-0.6,0,1); return np.clip(b,-0.5,0.5)
HF,HB=falten('front'),falten('back'); AMP=float(os.environ.get('TEE_FALT','0.010'))
smp=lambda A,P: map_coordinates(A,[P[...,1],P[...,0]],order=1,mode='nearest')
out={}
def fest(D,ed):   # Rand mit Tiefe 0 exakt schließen
    for i,j in ed: D[i,j]=0
    return D
SA=np.sin(AL); CA=np.cos(AL)
def welt(P,D,sg,yc):   # Fotolage + Tiefe -> 3D. Kamera schaut 8° von oben: Bildhöhe = z cos a + y' sin a (y' zur Kamera negativ)
    x=(P[...,0]-X0)/K; s=(Y0-P[...,1])/K; dd=D; z=(s+dd*SA)/CA; return np.stack([x,sg*D+yc,z],-1)
def ycen(P): zz=(Y0-P[...,1])/K; a=np.abs(P[...,0]-X0)/K; return 0.018*ss(0.10,0.45,zz)*(1-0.4*ss(.2,.35,a))-0.012*ss(0.27,0.45,a)*(1-ss(0.0,0.3,zz))
bf=rumpf(F); bb=rumpf(Fb); bbf=rumpf(B)   # bbf: Lage im Rückenfoto
afL,afR=aermel(F,'L'),aermel(F,'R'); phL,phR=aermel(B,'L'),aermel(B,'R')
FR=lambda P: P[:,::-1]
iu=(u>=UN[0]-1e-9)&(u<=UN[1]+1e-9); i0,i1=np.where(iu)[0][[0,-1]]
def teil(name,P,Ph,G,H,sg,kb,ks):
    D=tiefe(G,P,kb,ks,sg); n0=D.shape
    if name.startswith('rumpf'):
        D[:NS,0]=0; D[:NS,-1]=0; D[-1,(u<=UN[0])|(u>=UN[1])]=0
    else: D[:,0]=0; D[:,-1]=0
    D=np.where(np.isfinite(D),D,0); 
    a=np.abs(P[...,0]-X0)/K; zz=(Y0-P[...,1])/K
    q=np.linspace(0,1,D.shape[0])[:,None]; ru=name.startswith('rumpf'); of=ss(0.0,0.05,q) if ru else ss(0,0.12,1-q)
    n_=np.arange(len(D)); g_=lambda A,q_: gaussian_filter1d(A,q_,axis=0,mode='nearest')   # D² ist am Rand linear: Glätten entfernt Rasterstufen
    if ru:
        E=D**2; w1=1-ss(NS-14,NS-4,n_)[:,None]; w2=ss(NS+3,NS+12,n_)[:,None]*(1-ss(len(D)-8,len(D)-1,n_))[:,None]; E2=E.copy(); E2[:NS]=g_(E[:NS],4); E3=E.copy(); E3[NS:]=g_(E[NS:],3); D=np.sqrt(np.maximum(E+(E2-E)*w1+(E3-E)*w2,0))
    else: D=np.sqrt(np.maximum(g_(D**2,5),0)); D[:,0]=0; D[:,-1]=0
    if ru:
        k0=9; D[:k0]=D[k0]        # freier Rand: Tiefe am Saum läuft senkrecht aus
        D[-1,(u<=UN[0])|(u>=UN[1])]=0
        x_=P[-1,i0:i1+1,0]; t_=(x_-x_[0])/(x_[-1]-x_[0]); b_=np.maximum(t_*(1-t_),0); ok=b_>0.03; c_=np.polynomial.Polynomial.fit(t_[ok],(D[-1,i0:i1+1][ok]**2)/b_[ok]**0.9,4); 
        neu_=np.sqrt(np.maximum(c_(np.clip(t_,t_[ok][0],t_[ok][-1])),0)*b_**0.9); neu_=0.5*(neu_+neu_[::-1]); d_=np.zeros(D.shape[1]); d_[i0:i1+1]=neu_-D[-1,i0:i1+1]
        D+=d_[None]*np.exp(-(n_[::-1]/7.)**2)[:,None]; D=np.maximum(D,0)
        # Halsecken: Umgebung bei festem Rand entspannen
        w_=np.zeros_like(D); 
        for c0 in (i0,i1): w_=np.maximum(w_,np.exp(-((np.arange(D.shape[1])-c0)/9.)**2)[None]*np.exp(-(n_[::-1]/12.)**2)[:,None])
        w_[-1]=0; w_[:,[0,-1]]=0
        for _ in range(150): L_=0.25*(np.roll(D,1,0)+np.roll(D,-1,0)+np.roll(D,1,1)+np.roll(D,-1,1)); D=D+(L_-D)*np.clip(w_*1.3,0,1)
        of=of*ss(0,0.10,1-v)[:,None]
    else: k0=5; D[-k0:]=D[-k0-1]
    if ru:   # Saum im Umlauf als runde Ellipse, Rücken mit Schulterblättern und leichtem Einzug, weiche Längsfalten an der Seite
        xl,xr=P[:,:1,0],P[:,-1:,0]; xm_=np.clip(np.abs(P[...,0]-0.5*(xl+xr))/(0.5*(xr-xl)),0,1); zs=zz-zz[:1].mean(); el=D[:,D.shape[1]//2][:,None]*np.sqrt(np.maximum(1-xm_**2.2,0)); wb_=0.75*(1-ss(0.10,0.42,zs)); D=D+(el-D)*wb_
        if sg>0: D=D+(0.011*np.exp(-((zs-0.67)/0.085)**2)*(0.7+0.3*np.cos(xm_*9))-0.012*np.exp(-((zs-0.38)/0.12)**2))*np.clip(1-xm_**2,0,1)
        for x0_,b0_,a0_,ph_ in ((0.80,0.055,0.0042,0.0),(0.915,0.035,0.0034,1.3),(0.66,0.05,0.0022,2.4)): D=D+a0_*np.exp(-((xm_-x0_-0.02*np.sin(zs*14+ph_))/b0_)**2)*np.clip(D/0.03,0,1)*(0.55+0.45*np.sin(zs*9+ph_+sg))*(1-ss(0.36,0.50,zs))*ss(0.03,0.10,zs)
    h=AMP*smp(H,Ph)*np.clip(D/0.035,0,1)*of*(1-0.5*(1-ss(0.18,0.30,zz-zz[:1].mean())) if ru and sg>0 else 1)
    if name.startswith('rumpf'): h=h+0.0020*np.sin(P[...,0]*2*np.pi/270+(1.1 if sg<0 else 2.3))*(1-ss(-0.48,-0.12,zz))*np.clip(D/0.05,0,1)   # Fall des Saums
    X=welt(P,D+h,sg,ycen(P))
    if name.startswith('rumpf'):   # Saum eben (die Wölbung im Foto kommt nur vom Blick von oben)
        z0=X[0,0,2]; xm=np.abs(X[0,:,0]-X[0,:,0].mean())/(0.5*np.ptp(X[0,:,0])); e=z0+0.004-0.0075*(1-xm**5)+0.0010*np.cos(X[0,:,0]*24+sg)*(1-xm**2); X[...,2]+=(e-X[0,:,2])[None]*(1-ss(0,0.16,v))[:,None]
    out[name]=dict(P=P,Ph=Ph,D=D+h,sg=sg,X=X)
# Rückenfoto ist gespiegelt: linke Bildseite = rechte Bildseite des Vorderfotos
Fk=float(os.environ.get('TEE_KF','0.50')); Bk=float(os.environ.get('TEE_KB','0.44')); Sk=float(os.environ.get('TEE_KS','0.78'))
teil('rumpf_v',bf,bf,Gf,HF,-1,Fk,Sk); teil('rumpf_h',bb,FR(bbf),Gb,HB,1,Bk,Sk)
teil('arm_vL',afL,afL,Gf,HF,-1,Fk,Sk); teil('arm_vR',afR,afR,Gf,HF,-1,Fk,Sk)
teil('arm_hL',afL,phR,Gb,HB,1,Bk,Sk); teil('arm_hR',afR,phL,Gb,HB,1,Bk,Sk)
# Rumpfseite weicht unter dem anliegenden Ärmel etwas zurück, sonst ragt sie in den Ärmel
for w_ in ('rumpf_v','rumpf_h'):
    X=out[w_]['X']; Pz=out[w_]['P'][...,1]
    for sd,cx,sg_ in (('L',0,1),('R',-1,-1)):
        yA_,yC=F['A'+sd][1],F['cuf'+sd][-1][1]; b_=ss(yA_+4,yA_+45,Pz[:,cx])*(1-ss(yC+6,yC+60,Pz[:,cx])); a_=np.abs(X[...,0]-X[:,cx,0][:,None]); X[...,0]+=sg_*0.0010*b_[:,None]*np.exp(-(a_/0.030)**2)
# Armlochkante der Ärmel exakt auf den Rumpf legen (gleiche Punkte)
arows=np.arange(NS-1,NS-1+NA)[::-1]   # Schulter -> Achsel
for sd,cx in (('L',0),('R',-1)):
    for w in ('v','h'):
        E=out['rumpf_'+w]['X'][arows,cx]; A=out['arm_'+w+sd]['X']; d=E-A[0]; A+=d[None]*np.exp(-(np.linspace(0,1,NQ)/0.10)**2)[:,None,None]
        if w=='v': print(sd,'Armloch Abweichung mm',round(float(np.abs(d).max()*1000),2))
# ---- Kragen: Schleife vorn (Bild links->rechts), dann hinten zurück
# Halslinie: von oben ein Oval, Höhe aus den Fotos. Rumpf und Kragen folgen derselben Kurve.
YC=0.018; BV,BH=0.092,0.074; XC,XA=0.5*(F['NL'][0]+F['NR'][0]),0.5*(F['NR'][0]-F['NL'][0]); EX=2.15
ov=lambda x,xc,xa: np.maximum(1-np.abs(np.clip((x-xc)/xa,-1,1))**EX,0)**(1/EX)
def w3(xf,yi,xc,xa,b,sg,f=1.0,t=None): d=b*f*(ov(xf,xc,xa) if t is None else np.maximum(np.sin(np.pi*np.clip(t,0,1)),0)**0.92); return np.c_[(xf-X0)/K,YC+sg*d,((Y0-yi)/K+d*SA)/CA]
hin=lambda xf: c-xf          # Vorderfoto-x -> Rückenfoto-x
_o=np.argsort(np.array(B['neck'])[:,0]); nbx,nby=np.array(B['neck'])[_o].T; ynb=PC(nbx,nby); _t=np.array(B['topb']); ytb=PC(_t[:,0],_t[:,1])
for w_,sg_,b_ in (('rumpf_v',-1,BV),('rumpf_h',1,BH)):
    X=out[w_]['X']; P=out[w_]['P'][-1,i0:i1+1]; yi=P[:,1] if sg_<0 else ynb(np.clip(hin(P[:,0]),nbx[0],nbx[-1]))
    P=P.copy(); P[0]=(XC-XA,NY); P[-1]=(XC+XA,NY); yi=yi.copy(); yi[[0,-1]]=NY
    d_=w3(P[:,0],yi,XC,XA,b_,sg_,1.0,(u[i0:i1+1]-UN[0])/(UN[1]-UN[0]) if sg_<0 else None)-X[-1,i0:i1+1]; full=np.zeros((X.shape[1],3)); full[i0:i1+1]=d_; full[:i0]=d_[0]*np.exp(-(np.arange(i0)[::-1]/6.)**2)[:,None]; full[i1+1:]=d_[-1]*np.exp(-(np.arange(X.shape[1]-i1-1)/6.)**2)[:,None]
    ab=np.r_[np.cumsum(np.linalg.norm(np.diff(X[::-1],axis=0),axis=2),0)[::-1],np.zeros((1,X.shape[1]))]; X+=full[None]*np.exp(-(ab/0.045)**2)[...,None]
    # Halsecken beruhigen (Rand bleibt fest)
    w=np.zeros(ab.shape); 
    for c0 in (i0,i1): e=np.linalg.norm(X-X[-1,c0],axis=2); w=np.maximum(w,np.exp(-(e/0.045)**2))
    w[-1]=0; w[:,[0,-1]]=0
    for _ in range(60): L_=0.25*(np.roll(X,1,0)+np.roll(X,-1,0)+np.roll(X,1,1)+np.roll(X,-1,1)); X+=(L_-X)*np.clip(w,0,1)[...,None]
a_,b_=out['rumpf_v']['X'],out['rumpf_h']['X']
for c_ in (slice(0,i0+1),slice(i1,None)): m_=0.5*(a_[-1,c_]+b_[-1,c_]); a_[-1,c_]=m_; b_[-1,c_]=m_
for c_ in (0,-1): m_=0.5*(a_[NS-1:,c_]+b_[NS-1:,c_]); print('Schulter/Seite Versatz mm',round(float(np.abs(a_[-1,c_]-b_[-1,c_]).max()*1e3),2))
for w_ in ('rumpf_v','rumpf_h'):   # Schulterlinie bis zum Kragen glatt
    X=out[w_]['X']
    for rg in (slice(0,i0+1),slice(i1,None)):
        r_=X[-1,rg]; g_=np.stack([gaussian_filter1d(r_[:,k],3.5,mode='nearest') for k in range(3)],1); t_=np.arange(len(r_)); g_[[0,-1]]=r_[[0,-1]]; f_=np.minimum(1,np.minimum(t_,t_[::-1])/3.)[:,None]; d_=(g_-r_)*f_; X[:,rg]+=d_[None]*np.exp(-(np.arange(len(X))[::-1]/6.)**2)[:,None,None]
nf,nb_=110,100; th=np.linspace(0,1,nf); pf=C(F['neck'])(th); topf=C(F['topf'])(th)
xb=XC+XA*np.cos(np.linspace(0,np.pi,nb_)); pbk=np.c_[hin(xb),ynb(np.clip(hin(xb),nbx[0],nbx[-1]))]
tx0,tx1=F['topf'][0,0],F['topf'][-1,0]; TXC,TXA=0.5*(tx0+tx1),0.5*(tx1-tx0); xt=TXC+TXA*np.cos(np.linspace(0,np.pi,nb_)); topb=np.c_[hin(xt),ytb(np.clip(hin(xt),_t[0,0],_t[-1,0]))]
Nf=w3(pf[:,0],pf[:,1],XC,XA,BV,-1,1.0,th); Nb=w3(xb,pbk[:,1],XC,XA,BH,1); Tf=w3(topf[:,0],topf[:,1],TXC,TXA,BV,-1,0.80,th); Tb=w3(xt,topb[:,1],TXC,TXA,BH,1,0.80)
for q,o in ((0,-1),(-1,0)): m_=0.5*(Tb[q]+Tf[o]); w_=np.exp(-(np.arange(nb_)[::(1 if q==0 else -1)]/14.)**2)[:,None]; Tb=Tb+(m_-Tb[q])*w_; w_=np.exp(-(np.arange(nf)[::(1 if o==0 else -1)]/14.)**2)[:,None]; Tf=Tf+(m_-Tf[o])*w_
sn=np.sin(np.linspace(0,np.pi,nb_)); Tb[:,2]-=0.0030*sn**1.5; seam=np.vstack([Nf,Nb[1:-1]]); top=np.vstack([Tf,Tb[1:-1]]); n=len(seam)
for k in range(3): top[:,k]=gaussian_filter1d(top[:,k],4,mode='wrap')
# Kragennaht läuft über die Schulter ohne Knick; der Rumpf folgt derselben Kurve und wird über die Schulternaht hinweg gemeinsam geglättet
_e=np.minimum(np.linalg.norm(seam-seam[0],axis=1),np.linalg.norm(seam-seam[nf-1],axis=1)); _w=np.exp(-(_e/float(os.environ.get('TEE_ECKW','0.050')))**2)[:,None]; _sg=float(os.environ.get('TEE_ECKE','8'))
_g=lambda q: np.stack([gaussian_filter1d(q[:,k],_sg,mode='wrap') for k in range(3)],1)
def _rund(q):   # glätten, aber die Schulterecke bleibt auf ihrer Fotolage
    r=q+(_g(q)-q)*_w
    for k_ in (0,nf-1): r=r+(q[k_]-r[k_])*np.exp(-(np.linalg.norm(seam-seam[k_],axis=1)/0.075)**2)[:,None]
    return r
seam_a=seam.copy(); top=_rund(top); seam=_rund(seam); _ds=seam-seam_a
_Xv,_Xh=out['rumpf_v']['X'],out['rumpf_h']['X']; _tv=(u[i0:i1+1]-UN[0])/(UN[1]-UN[0]); _dv=np.stack([np.interp(_tv,th,_ds[:nf,k]) for k in range(3)],1)
_rx=np.r_[seam_a[nf-1,0],seam_a[nf:,0],seam_a[0,0]]; _rd=np.vstack([_ds[nf-1],_ds[nf:],_ds[0]]); _o2=np.argsort(_rx); _dh=np.stack([np.interp(_Xh[-1,i0:i1+1,0],_rx[_o2],_rd[_o2,k]) for k in range(3)],1); _dh[0]=_dv[0]; _dh[-1]=_dv[-1]
for X_,d_ in ((_Xv,_dv),(_Xh,_dh)):
    fl_=np.zeros((X_.shape[1],3)); fl_[i0:i1+1]=d_; fl_[:i0]=d_[0]*np.exp(-(np.arange(i0)[::-1]/8.)**2)[:,None]; fl_[i1+1:]=d_[-1]*np.exp(-(np.arange(X_.shape[1]-i1-1)/8.)**2)[:,None]
    ab_=np.r_[np.cumsum(np.linalg.norm(np.diff(X_[::-1],axis=0),axis=2),0)[::-1],np.zeros((1,X_.shape[1]))]; X_+=fl_[None]*np.exp(-(ab_/0.045)**2)[...,None]
_sk=_Xv[-1].copy()
_sc=np.r_[np.arange(1,i0),np.arange(i1+1,_Xv.shape[1]-1)]; _W=[]
for X_ in (_Xv,_Xh):
    w_=np.zeros(X_.shape[:2])
    for c0 in (i0,i1): w_=np.maximum(w_,np.exp(-(np.linalg.norm(X_-_Xv[-1,c0],axis=2)/0.050)**2))
    w_[:,[0,-1]]=0; w_[-1,i0:i1+1]=0; w_[0]=0; _W.append(np.where(w_<0.02,0,w_)[...,None])
for _ in range(int(os.environ.get('TEE_ECKN','220'))):
    N_=[]
    for X_,Y_ in ((_Xv,_Xh),(_Xh,_Xv)):
        up_=np.roll(X_,-1,0); up_[-1]=X_[-1]; up_[-1,_sc]=Y_[-2,_sc]; N_.append(0.25*(np.roll(X_,1,0)+up_+np.roll(X_,1,1)+np.roll(X_,-1,1)))
    for X_,L_,w_ in zip((_Xv,_Xh),N_,_W): X_+=(L_-X_)*w_
    m_=0.5*(_Xv[-1,_sc]+_Xh[-1,_sc]); m_[:,[0,2]]=_sk[_sc][:,[0,2]]; _Xv[-1,_sc]=m_; _Xh[-1,_sc]=m_   # Umriss der Schulter wie im Foto
cen=seam.mean(0); dirs=top-seam; tang=np.roll(seam,-1,0)-np.roll(seam,1,0); tang/=np.linalg.norm(tang,axis=1,keepdims=True)
nor=np.cross(tang,dirs); nor/=np.linalg.norm(nor,axis=1,keepdims=True)+1e-9
chk=((nor[:,:2])*(seam[:,:2]-cen[:2])).sum(1); nor*=np.where(np.median(chk)<0,-1,1)
for k in range(3): nor[:,k]=gaussian_filter1d(nor[:,k],5,mode='wrap')
for X_ in (_Xv,_Xh):   # Schulter läuft flach unter den Kragen
    for k_ in (0,nf-1): X_[...,2]-=float(os.environ.get('TEE_ABS','0.0'))*np.exp(-(np.linalg.norm(X_-seam[k_],axis=2)/0.026)**2)
from scipy.spatial import cKDTree as _KD   # Halsrand des Rumpfs an der Schulterecke 2 mm unter den Kragen ziehen, damit keine Spitze heraussteht
for X_ in (_Xv,_Xh):
    for r_,f_ in ((-1,1.),(-2,.7),(-3,.4),(-4,.15)):
        s_=slice(max(i0-6,0),i1+7); dd_,ii_=_KD(seam).query(X_[r_,s_]); _hi=cen-X_[r_,s_]; _hi[:,2]=0; _hi/=np.linalg.norm(_hi,axis=1,keepdims=True); _hi[:,2]=float(os.environ.get('TEE_HUB','-0.40')); _hi=_hi-float(os.environ.get('TEE_TIEF','0.4'))*nor[ii_]; X_[r_,s_]+=_hi*(float(os.environ.get('TEE_REIN','0.0036'))*f_*np.exp(-(dd_/0.018)**2)*np.exp(-(np.minimum(np.linalg.norm(seam[ii_]-seam[0],axis=1),np.linalg.norm(seam[ii_]-seam[nf-1],axis=1))/0.03)**2))[:,None]
m_=0.5*(_Xv[-1,_sc]+_Xh[-1,_sc]); _Xv[-1,_sc]=m_; _Xh[-1,_sc]=m_
prof=[(-0.05,-0.0062),(-0.005,0.0006),(0.03,0.0022),(0.10,0.0030),(0.25,0.0036),(0.45,0.0038),(0.65,0.0034),(0.82,0.0027),(0.93,0.0015),(0.985,-0.0002),(1.0,-0.0022),(0.985,-0.0042),(0.93,-0.0058),(0.80,-0.0066),(0.5,-0.0074),(0.25,-0.0078),(0.05,-0.0080),(-0.06,-0.0078)]
eck=np.minimum(np.linalg.norm(seam-seam[0],axis=1),np.linalg.norm(seam-seam[nf-1],axis=1)); dk=1-float(os.environ.get('TEE_DK','0.2'))*np.exp(-(eck/0.045)**2); dk[nf:]=np.minimum(dk[nf:],0.6); dk=np.stack([gaussian_filter1d(dk,6,mode='wrap')],1)
KR=np.array([seam+dirs*a+nor*b*(dk if b>0 or j_==0 else 1) for j_,(a,b) in enumerate(prof)]).transpose(1,0,2)
_we=np.exp(-(eck/float(os.environ.get('TEE_LB','0.020')))**2)[:,None]; _la=float(os.environ.get('TEE_LA','0.22'))   # Schulterecke: Kragenunterkante deckt den Halsrand ab
for j_,(a_,b_) in ((0,(-_la,-0.0012)),(1,(-_la*0.85,0.0010)),(2,(-_la*0.4,0.0024))): KR[:,j_]=KR[:,j_]*(1-_we)+(seam+dirs*a_+nor*b_)*_we
kph=np.array([[*(pf[i]+(topf[i]-pf[i])*np.clip(a,0,1)),0] if i<nf else [*(C(pf)(1-(i-nf+1)/(n-nf+1))+(C(topf)(1-(i-nf+1)/(n-nf+1))-C(pf)(1-(i-nf+1)/(n-nf+1)))*np.clip(a,0,1)),0] for i in range(n) for a,_ in prof]).reshape(n,len(prof),3)
# Flanke: zwei weiche Längsfalten ab der Achsel, die Kante selbst (Umriss vorn/hinten) bleibt liegen
_ff=float(os.environ.get('TEE_FLANKE','0.0085')); _sst=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
for k_ in ('rumpf_v','rumpf_h'):
    X_=out[k_]['X']; W_=np.where(X_[...,0]>0,X_[:,-1:,0],-X_[:,:1,0]); t_=np.abs(X_[...,0])/np.maximum(W_,1e-6); y_,z_=X_[...,1],X_[...,2]; s_=np.sign(X_[...,0])
    a_=_sst(0.72,0.90,t_)*_sst(-0.43,-0.30,z_)*(1-_sst(-0.13,-0.045,z_)); g_=lambda y0,b: np.exp(-0.5*((y_-y0)/b)**2)
    m_=g_(-0.030+0.06*(z_+0.2)*s_+0.004*np.sin(z_*15),0.0125)*(1-0.5*_sst(-0.12,-0.36,z_))+0.85*g_(0.034-0.09*(z_+0.2)+0.004*np.sin(z_*12+1),0.0135)
    X_[...,0]-=s_*_ff*a_*m_; X_[...,0]+=s_*0.0025*a_*g_(0.0,0.012)*(t_<0.999)
np.savez('form.npz',kragen=KR,kragen_ph=kph,prof=np.array(prof),nf=nf,u=u,v=v,NS=NS,NA=NA,NU=NU,NQ=NQ,i0=i0,i1=i1,seam=seam,
  **{k+'_'+q:w[q] for k,w in out.items() for q in ('P','Ph','D','X')})
for k,w in out.items(): print(k,w['X'].shape,'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%tuple(f(w['X'][...,i]) for i in range(3) for f in (np.min,np.max)))
print('Hals vorn y',round(float(Nf[:,1].min()),3),'hinten',round(float(Nb[:,1].max()),3))
