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
NS,NA,NU,NQ=104,76,150,56     # Zeilen Seite, Zeilen Armloch, Spalten Rumpf, Zeilen Ärmel
tS=np.linspace(0,1,NS)**1.0; tA=co(NA); UN=(0.30,0.70)
u=0.5-0.5*np.cos(np.linspace(0,np.pi,NU)); u=0.65*u+0.35*np.linspace(0,1,NU)
hS=0.655; v=np.r_[tS*hS,hS+(1-hS)*tA[1:]]   # Höhenparameter: Seite dann Armloch
def coons(b,t,l,r,u,v):   # b,t: (nu,2) unten/oben; l,r: (nv,2)
    U=u[None,:,None]; V=v[:,None,None]; return (1-V)*b[None]+V*t[None]+(1-U)*l[:,None]+U*r[:,None]-((1-U)*(1-V)*b[0]+U*(1-V)*b[-1]+(1-U)*V*t[0]+U*V*t[-1])
def rumpf(Q):
    L=np.vstack([C(Q['sideL'])(tS),C(Q['armL'])(tA)[1:]]); R=np.vstack([C(Q['sideR'])(tS),C(Q['armR'])(tA)[1:]])
    a,b=UN; T=np.where((u<a)[:,None],C(Q['shL'])(u/a),np.where((u>b)[:,None],C(Q['shR'])((u-b)/(1-b)),C(Q['neck'])((u-a)/(b-a))))
    # Halsausschnitt wirkt nur oben auf das Gitter: sonst stauchen sich die Spalten unter den Halsecken bis zur Brust hinunter
    t_=np.clip((u-a)/(b-a),0,1)[:,None]; nl,nr=C(Q['neck'])(0.),C(Q['neck'])(1.); T0=np.where(((u>=a)&(u<=b))[:,None],nl*(1-t_)+nr*t_,T); T1=np.stack([gaussian_filter1d(T0[:,k],5,mode='nearest') for k in (0,1)],1); T1[[0,-1]]=T[[0,-1]]
    ho=float(os.environ.get('TEE_HALSV','6')); return coons(C(Q['hem'])(u),T1,L,R,u,v)+(T-T1)[None]*(v**ho)[:,None,None]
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
    body=np.vstack([d('hem'),d('sideR',200),d('armR'),d('shR')[::-1],nk[::-1],d('shL')[::-1],d('armL')[::-1],d('sideL',200)[::-1]])
    lab=np.zeros((H,W),np.int32); f=lambda P,k: cv2.fillPoly(lab,[np.round((P*r)*16).astype(np.int32)],k,shift=4)
    f(body,1)
    # Verlängerung über die Öffnungen hinaus = freier Rand (Neumann): Nachbarn außerhalb werden einfach weggelassen, wenn sie an einer Öffnung liegen
    op=np.zeros((H,W),np.uint8)
    for P in (d('hem'),d('armL')[4:-3],d('armR')[4:-3],nk): cv2.polylines(op,[np.round(P*r*16).astype(np.int32)],False,1,thickness=5,shift=4)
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
for s_,o_ in (('L','R'),('R','L')):   # Armloch hinten: Kante aus dem Rückenfoto, Enden auf Achsel und Schulterspitze der Vorderseite
    a_=np.array(B['arm'+o_])*[-1,1]+[c,0]; f_=np.array(F['arm'+s_]); L_=np.r_[0,np.cumsum(np.hypot(*np.diff(a_,axis=0).T))]; L_/=L_[-1]; Fb['arm'+s_]=a_+(f_[0]-a_[0])*(1-L_)[:,None]+(f_[-1]-a_[-1])*L_[:,None]
Fb['neck']=nb
Gf,labf,r=feld(F,F['neck'],0); Gb,labb,_=feld(Fb,Fb['neck'],0)
def tiefe(G,P,kb,ks,s):
    x=map_coordinates(G,[P[...,1]*r-0.25,P[...,0]*r-0.25],order=1,mode='nearest'); d=np.sqrt(np.maximum(2*x,0))/K
    a=np.abs(P[...,0]-X0); k=kb+(ks-kb)*ss(*TA,a)*(1-ss(*TY,P[...,1])); k=k*(1-0.30*(1-ss(90,330,P[...,1]))*(1-ss(*TN,a)))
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
_top=gaussian_filter1d(np.array([np.where(af[:,x_])[0][0] if af[:,x_].any() else 400. for x_ in range(af.shape[1])],float),6)
def grat(P):   # nahe der Schulter: Grat genau auf der Fotolinie, Stoff fällt nach vorn und hinten ab (sonst schaut die Rückseite über die Schulter)
    t=(P[...,1]-np.interp(P[...,0],np.arange(len(_top)),_top))/K; return (1-ss(0.01,0.17,t))*ss(92,135,np.abs(P[...,0]-536))
def welt(P,D,sg,yc):   # Fotolage + Tiefe -> 3D. Kamera schaut 8° von oben: Bildhöhe = z cos a + y' sin a (y' zur Kamera negativ)
    x=(P[...,0]-X0)/K; s=(Y0-P[...,1])/K; dd=D; z=(s+dd*SA*(1-2*grat(P)))/CA; return np.stack([x,sg*D+yc,z],-1)
def ycen(P): zz=(Y0-P[...,1])/K; a=np.abs(P[...,0]-X0)/K; return 0.018*ss(0.10,0.45,zz)*(1-0.4*ss(.2,.35,a))-0.012*ss(0.27,0.45,a)*(1-ss(0.0,0.3,zz))
bf=rumpf(F); bb=rumpf(Fb); bbf=rumpf(B)   # bbf: Lage im Rückenfoto
FR=lambda P: P[:,::-1]
def _ruhig(P,ecken,rad=110.,it=400):   # Gitter neben den Halsecken entspannen (sonst überschlagen sich Maschen und das Foto bekommt dort Haken)
    P0=P.copy(); w=np.zeros(P.shape[:2])
    for e in ecken: w=np.maximum(w,1-ss(0.45*rad,rad,np.hypot(*(P0-e).transpose(2,0,1))))
    w[[0,-1]]=0; w[:,[0,-1]]=0; 
    r_=lambda i,j: np.roll(np.roll(P,-i,0),-j,1)
    for _ in range(it*3):   # Winslow-Glättung: verhindert überschlagene Maschen auch an einspringenden Ecken
        Pu=0.5*(r_(0,1)-r_(0,-1)); Pv=0.5*(r_(1,0)-r_(-1,0)); al=(Pv**2).sum(-1,keepdims=True); ga=(Pu**2).sum(-1,keepdims=True); be=(Pu*Pv).sum(-1,keepdims=True)
        Z=(al*(r_(0,1)+r_(0,-1))+ga*(r_(1,0)+r_(-1,0))-0.5*be*(r_(1,1)-r_(1,-1)-r_(-1,1)+r_(-1,-1)))/(2*(al+ga)+1e-9); P=P+(Z-P)*(0.8*w)[...,None]
    return P
bf=_ruhig(bf,(F['NL'],F['NR']))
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
        E=D**2; w1=1-ss(NS-14,NS-4,n_)[:,None]; w2=ss(NS+3,NS+12,n_)[:,None]*(1-ss(len(D)-8,len(D)-1,n_))[:,None]; E2=E.copy(); E2[:NS]=g_(E[:NS],4); E3=E.copy(); E3[NS:]=g_(E[NS:],3); iu0=int(np.sum(u<UN[0])); iu1=int(np.sum(u<=UN[1])); E3[NS:,:iu0]=gaussian_filter1d(E3[NS:,:iu0],3,axis=1,mode='nearest'); E3[NS:,iu1:]=gaussian_filter1d(E3[NS:,iu1:],3,axis=1,mode='nearest'); D=np.sqrt(np.maximum(E+(E2-E)*w1+(E3-E)*w2,0))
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
        if sg>0: D=D+(0.007*np.exp(-((zs-0.67)/0.10)**2)*(0.7+0.3*np.cos(xm_*9))-0.005*np.exp(-((zs-0.38)/0.14)**2))*np.clip(1-xm_**2,0,1)
        gx_=lambda c_,b_: np.exp(-0.5*((a-c_)/b_)**2); gz_=lambda c_,o_,u_: np.exp(-0.5*np.where(zz>c_,(zz-c_)/o_,(zz-c_)/u_)**2); rd_=np.clip(1-xm_**4,0,1)   # enges Sportshirt: Brust, Schulterblätter, Rückenfurche, Taille
        if sg<0: D=D+rd_*(0.0110*gx_(0.098,0.062)*gz_(0.222,0.10,0.036)-0.0030*gx_(0.0,0.014)*gz_(0.02,0.10,0.09)-0.0060*gz_(-0.02,0.09,0.10)+0.0030*gx_(0.055,0.03)*gz_(0.06,0.05,0.05))
        else: D=D+rd_*(0.0060*gx_(0.105,0.050)*gz_(0.235,0.07,0.07)-0.0026*gx_(0.0,0.034)*gz_(0.10,0.13,0.15)-0.0110*gz_(-0.03,0.09,0.09)+0.0040*gx_(0.05,0.03)*gz_(-0.05,0.08,0.08))
    h=AMP*smp(H,Ph)*np.clip(D/0.035,0,1)*of*(1-0.5*(1-ss(0.18,0.30,zz-zz[:1].mean())) if ru and sg>0 else 1)
    if ru: h=h*(1-0.45*(1-ss(0.16,0.26,zs)))   # Saumfalten in der Mitte: Umriss von der Seite ohne Kerbe
    if ru: h=h*(1-0.55*ss(0.42,0.75,xm_)*(1-ss(0.30,0.42,zs)))   # Saumfalten an der Seite flacher, sonst Kerbe im Umriss
    if name.startswith('rumpf'): h=h+0.0006*np.sin(P[...,0]*2*np.pi/270+(1.1 if sg<0 else 2.3))*(1-ss(-0.48,-0.12,zz))*np.clip(D/0.05,0,1)   # Fall des Saums
    X=welt(P,D+h,sg,ycen(P))
    if name.startswith('rumpf'):   # Saum eben (die Wölbung im Foto kommt nur vom Blick von oben)
        z0=X[0,0,2]; xm=np.abs(X[0,:,0]-X[0,:,0].mean())/(0.5*np.ptp(X[0,:,0])); e=z0+0.004-0.0075*(1-xm**5)+0.0010*np.cos(X[0,:,0]*24+sg)*(1-xm**2); X[...,2]+=(e-X[0,:,2])[None]*(1-ss(0,0.16,v))[:,None]
    out[name]=dict(P=P,Ph=Ph,D=D+h,sg=sg,X=X)
# Rückenfoto ist gespiegelt: linke Bildseite = rechte Bildseite des Vorderfotos
Fk=float(os.environ.get('TEE_KF','0.58')); Bk=float(os.environ.get('TEE_KB','0.50')); Sk=float(os.environ.get('TEE_KS','0.78'))
teil('rumpf_v',bf,bf,Gf,HF,-1,Fk,Sk); teil('rumpf_h',bb,FR(bbf),Gb,HB,1,Bk,Sk)
# Armlochkante: Tiefe als ruhige Kurve zwischen Schulterspitze und Achsel, Seitennaht vorn/hinten gleich
_Av,_Ah=out['rumpf_v'],out['rumpf_h']
def _aus(P,cxs,R_,dq):   # Korrektur weich in die Fläche auslaufen lassen (abklingende Membran)
    r=0.25; H_,W_=260,280; lab=np.zeros((H_,W_),np.uint8); rand=np.concatenate([P[0],P[1:NS,-1],P[NS:,-1],P[-1,::-1],P[NS:,0][::-1],P[:NS,0][::-1]]); cv2.fillPoly(lab,[np.round(rand*r).astype(np.int32)],1); lab=cv2.dilate(lab,np.ones((3,3),np.uint8)); w=np.zeros((H_,W_)); v_=np.zeros((H_,W_))
    for cx in cxs:
        L=P[R_,cx]*r; t=np.linspace(0,1,400); i_=np.linspace(0,1,len(L)); q=np.stack([np.interp(t,i_,L[:,k]) for k in (0,1)],1); qv=np.interp(t,i_,dq[cx]); np.add.at(w,(np.round(q[:,1]).astype(int),np.round(q[:,0]).astype(int)),1); np.add.at(v_,(np.round(q[:,1]).astype(int),np.round(q[:,0]).astype(int)),qv)
    v_=np.where(w>0,v_/np.maximum(w,1),0); idx=-np.ones((H_,W_),int); ys,xs=np.where(lab>0); idx[ys,xs]=np.arange(len(ys)); n=len(ys); dg=np.full(n,1/(float(os.environ.get('TEE_AL','0.16'))*K*r)**2); rows,cols,vals=[],[],[]
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        j=idx[np.clip(ys+dy,0,H_-1),np.clip(xs+dx,0,W_-1)]; k=j>=0; rows.append(np.arange(n)[k]); cols.append(j[k]); vals.append(-np.ones(k.sum())); dg+=k
    f=np.where(w[ys,xs]>0,1e4,0); A=sp.csr_matrix((np.r_[np.concatenate(vals),dg+f],(np.r_[np.concatenate(rows),np.arange(n)],np.r_[np.concatenate(cols),np.arange(n)])),shape=(n,n)); x=sl.spsolve(A.tocsc(),f*v_[ys,xs]); G=np.zeros((H_,W_)); G[ys,xs]=x
    from scipy.ndimage import distance_transform_edt as edt
    ix=edt(lab==0,return_distances=False,return_indices=True); G=gaussian_filter(G[ix[0],ix[1]],1.5); return map_coordinates(G,[P[...,1]*r,P[...,0]*r],order=1,mode='nearest')
for o_,sg,tm in ((_Av,-1,float(os.environ.get('TEE_AV','0.072'))),(_Ah,1,float(os.environ.get('TEE_AH','0.076')))):
    X=o_['X']; P=o_['P']; R_=np.arange(NS-1,len(X)); dq={}
    for cx in (0,-1):
        e=X[R_,cx]; al=np.r_[0,np.cumsum(np.hypot(*np.diff(P[R_,cx],axis=0).T))]; t=al/al[-1]; ist=np.abs(e[:,1]-ycen(P[R_,cx])); zh=P[R_,cx,1]; sh=(zh[0]-zh)/(zh[0]-zh[-1]); sm=0.44; xx_=np.where(sh<sm,(sm-sh)/sm,(sh-sm)/(1-sm)); pr=tm*np.where(sh<sm,np.maximum(1-np.clip(xx_,0,1)**2.3,0)**(1/2.0),np.maximum(1-np.clip(xx_,0,1)**2.5,0)**(1/2.3)); pr=gaussian_filter1d(pr,1.5,mode='nearest'); pr[[0,-1]]=0; ziel=pr; dq[cx]=ziel-ist; print('Armloch Tiefe mm ist',(ist[::12]*1e3).round(),'soll',(ziel[::12]*1e3).round())
    d_=_aus(P,(0,-1),R_,dq); d_=d_*np.clip(np.abs(o_['D'])/0.05,0,1)
    for cx in (0,-1): d_[R_,cx]=dq[cx]; 
    X[...,1]+=sg*d_; X[...,2]+=d_*SA*(1-2*grat(P))/CA; o_['D']=o_['D']+d_   # Höhe im Bild bleibt gleich, wenn sich die Tiefe ändert
_m=0.5*(_Av['X'][:NS,[0,-1]]+_Ah['X'][:NS,[0,-1]]); _Av['X'][:NS,[0,-1]]=_m; _Ah['X'][:NS,[0,-1]]=_m
_X=_Ah['X']; _P=_Ah['P']; _R=np.arange(NS-1,len(_X)); _t=np.linspace(0,1,len(_R)); _g=float(os.environ.get('TEE_RAUS','0.005'))*np.sin(np.pi*_t**0.95)**2.0   # hintere Armlochkante steht wie im Foto etwas weiter außen: Innenseite schaut hervor
for cx,sg in ((0,-1),(-1,1)):
    f_=_aus(_P,(cx,),_R,{cx:_g}); f_[:NS,cx]=0; f_[_R,cx]=_g; f_[:NS]*=np.clip(np.abs(_Ah['D'][:NS])/0.06,0,1); _X[...,0]+=sg*f_
_XH=_Ah['X']; 
for X_ in (_Av['X'],_Ah['X']):   # Übergang unter der Achsel ohne Knick, Kanten bleiben fest
    w_=np.zeros(X_.shape[:2])
    for cx in (0,-1): w_=np.maximum(w_,1-ss(0.030,0.085,np.linalg.norm(X_-X_[NS-1,cx],axis=2)))
    w_[:,[0,-1]]=0; w_[[0,-1]]=0
    for _ in range(int(os.environ.get('TEE_ACH','70'))): X_+=(0.25*(np.roll(X_,1,0)+np.roll(X_,-1,0)+np.roll(X_,1,1)+np.roll(X_,-1,1))-X_)*w_[...,None]
_l=np.linspace(0,1,_XH.shape[1]); _XH[...,2]-=(float(os.environ.get('TEE_LANG','0.016'))*np.sin(np.pi*u)[None]**1.3*(1-ss(0,0.45,v))[:,None])   # Rücken hängt in der Mitte etwas tiefer, wie im Foto
# ---- Kragen: Schleife vorn (Bild links->rechts), dann hinten zurück
# Halslinie: von oben ein Oval, Höhe aus den Fotos. Rumpf und Kragen folgen derselben Kurve.
E_=lambda k,d: float(os.environ.get(k,d)); YC=0.018; BV,BH=float(os.environ.get('TEE_BV','0.092')),float(os.environ.get('TEE_BH','0.074')); XC,XA=0.5*(F['NL'][0]+F['NR'][0]),0.5*(F['NR'][0]-F['NL'][0]); EX=2.15
ov=lambda x,xc,xa: np.maximum(1-np.abs(np.clip((x-xc)/xa,-1,1))**EX,0)**(1/EX)
def w3(xf,yi,xc,xa,b,sg,f=1.0,t=None):
    d=b*f*(ov(xf,xc,xa) if t is None else np.maximum(np.sin(np.pi*np.clip(t,0,1)),0)**0.92); z=((Y0-yi)/K+d*SA)/CA
    if sg>0 and f==1.0: g=((Y0-NY)/K)/CA-E_('TEE_HF','0.16')*d; z=g-0.004*np.log1p(np.exp((g-z)/0.004))+0.004*np.log(2)*np.exp(-d/0.02)   # Naht hinten fällt ab der Schulter ab, sonst steht der Kragen als Lasche über der Schulter
    return np.c_[(xf-X0)/K,YC+sg*d,z]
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
        r_=X[-1,rg]; g_=np.stack([gaussian_filter1d(r_[:,k],6,mode='nearest') for k in range(3)],1); t_=np.arange(len(r_)); g_[[0,-1]]=r_[[0,-1]]; f_=np.minimum(1,np.minimum(t_,t_[::-1])/3.)[:,None]; d_=(g_-r_)*f_; X[:,rg]+=d_[None]*np.exp(-(np.arange(len(X))[::-1]/6.)**2)[:,None,None]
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
        s_=slice(max(i0-6,0),i1+7); dd_,ii_=_KD(seam).query(X_[r_,s_]); _hi=cen-X_[r_,s_]; _hi[:,2]=0; _hi/=np.linalg.norm(_hi,axis=1,keepdims=True); _hi[:,2]=float(os.environ.get('TEE_HUB','-0.15')); _hi=_hi-float(os.environ.get('TEE_TIEF','0.4'))*nor[ii_]; X_[r_,s_]+=_hi*(float(os.environ.get('TEE_REIN','0'))*f_*np.exp(-(dd_/0.018)**2)*np.exp(-(np.minimum(np.linalg.norm(seam[ii_]-seam[0],axis=1),np.linalg.norm(seam[ii_]-seam[nf-1],axis=1))/0.03)**2))[:,None]
m_=0.5*(_Xv[-1,_sc]+_Xh[-1,_sc]); _Xv[-1,_sc]=m_; _Xh[-1,_sc]=m_
# Rumpf bleibt überall unter dem Kragen: in Kragenrichtung (a) und nach außen (b) gemessen, alles darüber wird nach innen gelegt
_du=dirs/np.linalg.norm(dirs,axis=1,keepdims=True)
# Bündiger Kragen wie im Foto: Halsrand des Rumpfs liegt genau auf der Naht, der Kragen setzt dort ohne Stufe an
_ring=np.vstack([seam,seam[:1]]); _fi=np.linspace(0,1,40)[:,None]; _fein=np.vstack([a_*(1-_fi)+b_*_fi for a_,b_ in zip(_ring[:-1],_ring[1:])]); _kf=_KD(_fein)
for X_ in (_Xv,_Xh):
    rg=np.arange(i0,i1+1); ziel_=_fein[_kf.query(X_[-1,rg])[1]]; ziel_[0]=seam[0]; ziel_[-1]=seam[nf-1]
    if np.linalg.norm(X_[-1,i0]-seam[0])>np.linalg.norm(X_[-1,i0]-seam[nf-1]): ziel_[0],ziel_[-1]=seam[nf-1].copy(),seam[0].copy()
    if X_ is _Xh:   # hinten liegt die erste Masche sonst 32 mm auseinander: Punkte entlang der Naht gleichmäßiger verteilen
        pfad=np.vstack([seam[nf-1:],seam[:1]])[::-1]; sp_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pfad,axis=0),axis=1))]; _pf=np.array([[np.interp(t_,sp_,pfad[:,k]) for k in range(3)] for t_ in np.linspace(0,sp_[-1],6000)]); s_=_KD(_pf).query(ziel_)[1]/5999.*sp_[-1]; s_[0]=0; s_[-1]=sp_[-1]; k_=np.arange(len(s_)-1); sh_=lambda q: np.r_[0,(q[1]-0.013)*np.exp(-(k_/3.0)**1.5)]
        s2_=s_-sh_(s_)+sh_((sp_[-1]-s_)[::-1])[::-1]; assert (np.diff(s2_)>0).all(); ziel_=np.stack([np.interp(s2_,sp_,pfad[:,k]) for k in range(3)],1)
    d_=ziel_-X_[-1,rg]; print('Naht Abstand mm',round(float(np.linalg.norm(d_,axis=1).max()*1e3),2)); fl_=np.zeros((X_.shape[1],3)); fl_[rg]=d_; fl_[:i0]=d_[0]*np.exp(-(np.arange(i0)[::-1]/6.)**2)[:,None]; fl_[i1+1:]=d_[-1]*np.exp(-(np.arange(X_.shape[1]-i1-1)/6.)**2)[:,None]; X_+=fl_[None]*np.exp(-(np.arange(len(X_))[::-1]/5.)**2)[:,None,None]
m_=0.5*(_Xv[-1,_sc]+_Xh[-1,_sc]); _Xv[-1,_sc]=m_; _Xh[-1,_sc]=m_
for c_,r_ in ((i0,-1),(i1,1)):   # erste Maschen der Schulternaht neben dem Kragen: gerade Linie statt kleinem Höcker
    a0_,a3_=_Xv[-1,c_].copy(),_Xv[-1,c_+3*r_].copy()
    for k_ in (1,2): _Xv[-1,c_+k_*r_]=_Xh[-1,c_+k_*r_]=a0_+(a3_-a0_)*k_/3.
dd_,ii_=_KD(seam[:nf]).query(_Xv); q_=_Xv-seam[ii_]; b_=(q_*nor[ii_]).sum(-1); a_=(q_*_du[ii_]).sum(-1); e_=np.maximum(b_-np.maximum(-a_,0)*0.30,0)*(1-ss(0.02,0.07,dd_)); e_[-1]=0; e_=gaussian_filter(e_,2.0); e_[-1]=0; _Xv-=nor[ii_]*e_[...,None]; print('Brust am Kragen mm',round(float(e_.max()*1e3),2))   # vorn unter dem Kragen kein Wulst
_ek=np.minimum(np.linalg.norm(seam[:nf]-seam[0],axis=1),np.linalg.norm(seam[:nf]-seam[nf-1],axis=1))[ii_]; b_=((_Xv-seam[ii_])*nor[ii_]).sum(-1); a_=((_Xv-seam[ii_])*_du[ii_]).sum(-1); e_=np.maximum(-0.10*np.maximum(-a_,0)-b_,0)*(1-ss(0.008,0.055,dd_))*ss(0.03,0.08,_ek); e_[-1]=0; e_=gaussian_filter(e_,1.5); e_[-1]=0; _Xv+=nor[ii_]*e_[...,None]; _mi=(i0+i1)//2; print('Mitte vorn Kragenansatz',seam[nf//2].round(4),'Stoff',[tuple(_Xv[r_,_mi].round(4)) for r_ in (-1,-2,-3,-4,-6,-9)]); print('Brust an Kragen angeschlossen mm',round(float(e_.max()*1e3),2))
# Brust läuft vom Kragenansatz gerade weiter statt erst steil abzufallen (sonst steht der Kragen von der Seite als Nase vor)
_ar=np.r_[np.cumsum(np.linalg.norm(np.diff(_Xv[::-1],axis=0),axis=2),0)[::-1],np.zeros((1,_Xv.shape[1]))]; _LL=0.062; _hoch=0
for j_ in range(i0+1,i1):
    r_=np.arange(len(_Xv)-1,-1,-1); s_=_ar[r_,j_]; k_=s_<_LL; e_=np.array([np.interp(_LL,s_,_Xv[r_,j_,q]) for q in range(3)]); a0_=_Xv[-1,j_]; t_=(s_[k_]/_LL)[:,None]; ch_=a0_*(1-t_)+e_*t_; nn_=nor[_KD(seam[:nf]).query(a0_)[1]]; h_=((ch_-_Xv[r_[k_],j_])*nn_).sum(1); h_=np.maximum(h_,0)+float(os.environ.get('TEE_BB','0.0'))*np.sin(np.pi*t_[:,0])**2; w_=ss(0,0.05,min(np.linalg.norm(a0_-seam[0]),np.linalg.norm(a0_-seam[nf-1])))*0.92; h_=gaussian_filter1d(h_,1.5,mode='nearest'); h_[0]=0; _hoch=max(_hoch,float((h_*w_).max())); _Xv[r_[k_],j_]+=nn_*(h_*w_)[:,None]
print('Brust unter dem Kragen aufgefüllt mm',round(_hoch*1e3,1))
# Brust neben dem Kragen darf nicht weiter vorstehen als in der Mitte (sonst Absatz unter dem Kragen in der Seitenansicht)
_mc=(i0+i1)//2; _zc,_yc=_Xv[::-1,_mc,2],_Xv[::-1,_mc,1]; _oz=np.argsort(_zc); _zc,_yc=_zc[_oz],_yc[_oz]; _z1,_y1=_zc[-1],_yc[-1]
for _it in range(2):
    _yg=np.where(_Xv[...,2]<=_z1,np.interp(_Xv[...,2],_zc,_yc),_y1+(_Xv[...,2]-_z1)*0.85); _ax=np.abs(_Xv[...,0]); _er=np.maximum(_yg+0.007*(_ax/0.12)**2-_Xv[...,1],0)*(1-ss(0.13,0.21,_ax))*ss(0.30,0.37,_Xv[...,2]); _er=np.maximum(gaussian_filter(_er,(2.5,2.5)),0.6*_er); _er[-1]=0; _er[-2]*=.5; print('Brust seitlich zurück mm',round(float(_er.max()*1e3),1)); _Xv[...,1]+=_er; _Xv[...,2]-=_er*SA/CA
for w_ in _W: w_[-1]=0
for _ in range(int(os.environ.get('TEE_ECKM','40'))):   # Umgebung der Ecke nach dem Einrasten entspannen, Halsrand und Schulterlinie bleiben fest
    for X_,w_ in zip((_Xv,_Xh),_W): X_+=(0.25*(np.roll(X_,1,0)+np.roll(X_,-1,0)+np.roll(X_,1,1)+np.roll(X_,-1,1))-X_)*w_
for _ in range(0):
    for X_ in (_Xv,_Xh):
        dd_,ii_=_KD(seam).query(X_); q_=X_-seam[ii_]; a_=(q_*_du[ii_]).sum(-1); b_=(q_*nor[ii_]).sum(-1); e_=np.maximum(b_-(-0.0014+np.maximum(-a_-0.003,0)*0.55),0)*(1-ss(0.022,0.045,dd_)); e_=np.maximum(e_,gaussian_filter(e_,2.0)); X_-=nor[ii_]*e_[...,None]
    m_=0.5*(_Xv[-1,_sc]+_Xh[-1,_sc]); _Xv[-1,_sc]=m_; _Xh[-1,_sc]=m_
# Unter den Halsecken knickt das Gitter (auf hellem Stoff als Linie sichtbar): Tiefe y(x,z) dort gitterunabhängig durch örtliche Parabelflächen ersetzen
def flaeche(X_,zo_,sg_=0.016,k_=360):
    q_=X_.reshape(-1,3); T_=_KD(q_[:,[0,2]]); y_=q_[:,1].copy(); m_=np.where(zo_.ravel()>0.01)[0]; d_,i_=T_.query(q_[m_][:,[0,2]],k=k_,workers=4); dx_=q_[i_][...,0]-q_[m_][:,None,0]; dz_=q_[i_][...,2]-q_[m_][:,None,2]
    w_=np.exp(-0.5*(d_/sg_)**2); rr_=np.sort(T_.query(q_[:,[0,2]],k=7,workers=4)[0],1)[:,-1]**2; w_=w_*rr_[i_]   # dichte Stellen zählen nicht mehr als dünne
    M_=np.stack([np.ones_like(dx_),dx_/sg_,dz_/sg_,(dx_/sg_)**2,dx_*dz_/sg_**2,(dz_/sg_)**2],-1); A_=np.einsum('nki,nk,nkj->nij',M_,w_,M_); b_=np.einsum('nki,nk,nk->ni',M_,w_,q_[i_][...,1]); A_=A_+np.eye(6)*1e-6*np.trace(A_,axis1=1,axis2=2)[:,None,None]; n_=np.linalg.solve(A_,b_[...,None])[:,0,0]
    y_[m_]+=(n_-y_[m_])*zo_.ravel()[m_]; return y_.reshape(X_.shape[:2])
_kd=_KD(np.vstack([seam,seam[:1]]))
for X_ in (_Xv,_Xh):
    ds_=_kd.query(X_)[0]; ax_=np.abs(X_[...,0]); zo_=ss(0.002,0.016,ds_)*(1-ss(0.15,0.19,ax_)*ss(0.36,0.40,X_[...,2]))*(1-ss(0.19,0.23,ax_))*ss(0.10,0.18,X_[...,2])*(1-ss(0.44,0.46,X_[...,2])); a0_=X_[...,1].copy()
    for _ in range(2): X_[...,1]=flaeche(X_,zo_)
    print('Halsecke geglättet mm',round(float(np.abs(X_[...,1]-a0_).max()*1e3),2))
np.savez('vorher.npz',Xh=_Xh,Xv=_Xv,seam=seam,nf=nf,i0=i0,i1=i1,NS=NS)
exec(open('blatt_code.py').read())
prof=[(-0.03,-0.0014),(0.0,0.0001),(0.03,0.0006),(0.10,0.0016),(0.25,0.0030),(0.45,0.0038),(0.65,0.0034),(0.82,0.0027),(0.93,0.0015),(0.985,-0.0002),(1.0,-0.0022),(0.985,-0.0042),(0.93,-0.0058),(0.80,-0.0066),(0.5,-0.0074),(0.25,-0.0078),(0.05,-0.0080),(-0.06,-0.0078)]
eck=np.minimum(np.linalg.norm(seam-seam[0],axis=1),np.linalg.norm(seam-seam[nf-1],axis=1)); dk=1-float(os.environ.get('TEE_DK','0.2'))*np.exp(-(eck/0.045)**2); dk[nf:]=np.minimum(dk[nf:],0.6); dk=np.stack([gaussian_filter1d(dk,6,mode='wrap')],1)
_kd=float(os.environ.get('TEE_KRD','0.34'))   # Kragen flach wie im Foto
_kd=_kd+0.0*np.exp(-(eck/0.05)**2)[:,None]
KR=np.array([seam+dirs*a+nor*b*((dk*_kd) if b>0 else dk if j_==0 else 1) for j_,(a,b) in enumerate(prof)]).transpose(1,0,2)
_we=np.exp(-(eck/float(os.environ.get('TEE_LB','0.020')))**2)[:,None]*0; _la=float(os.environ.get('TEE_LA','0.22'))   # Schulterecke: Kragenunterkante deckt den Halsrand ab
for j_,(a_,b_) in ((0,(-_la*1.7,-0.0045)),(1,(-_la*0.85,0.0003)),(2,(-_la*0.4,0.0013))): KR[:,j_]=KR[:,j_]*(1-_we)+(seam+dirs*a_+nor*b_)*_we
# unterste Kragenreihe liegt genau auf dem Stoffrand (Sehnen des Netzes), sonst klafft hinten an der Ecke ein Spalt
_t9=np.linspace(0,1,24)[:,None]
_seg=lambda R: np.vstack([a_*(1-_t9)+b_*_t9 for a_,b_ in zip(R[:-1],R[1:])])
_kv=_seg(_Xv[-1,i0:i1+1]); _kh=_seg(_Xh[-1,i0:i1+1]); _r0=np.empty_like(seam)
_r0[:nf]=_kv[_KD(_kv).query(seam[:nf])[1]]; _r0[nf:]=_kh[_KD(_kh).query(seam[nf:])[1]]
print('Kragenrand Weg mm',round(float(np.linalg.norm(_r0-seam,axis=1).max()*1e3),2)); KR[:,0]=_r0-_du*0.0008-nor*0.0020; KR[:,1]=0.5*(seam+_r0)-nor*0.0006   # Unterkante taucht in den Stoff ein
# Kragen vorn in der Mitte etwas flacher legen: Kante läuft von der Seite rund in die Brust statt als Nase
_wk=np.zeros(len(KR)); _wk[:nf]=1-ss(float(os.environ.get('TEE_KW0','0.012')),float(os.environ.get('TEE_KW1','0.10')),np.abs(seam[:nf,0])); _th=np.radians(float(os.environ.get('TEE_KRN','12')))*_wk; _o=KR-KR[:,:1]; _sk=(1+float(os.environ.get('TEE_KS','0.08'))*_wk)[:,None]
KR=KR[:,:1]+np.stack([_o[...,0],(_o[...,1]*np.cos(_th)[:,None]+_o[...,2]*np.sin(_th)[:,None])*_sk,(_o[...,2]*np.cos(_th)[:,None]-_o[...,1]*np.sin(_th)[:,None])*_sk],-1)
kph=np.array([[*(pf[i]+(topf[i]-pf[i])*np.clip(a,0,1)),0] if i<nf else [*(C(pf)(1-(i-nf+1)/(n-nf+1))+(C(topf)(1-(i-nf+1)/(n-nf+1))-C(pf)(1-(i-nf+1)/(n-nf+1)))*np.clip(a,0,1)),0] for i in range(n) for a,_ in prof]).reshape(n,len(prof),3)
# Flanke: zwei weiche Längsfalten ab der Achsel, die Kante selbst (Umriss vorn/hinten) bleibt liegen
_ff=float(os.environ.get('TEE_FLANKE','0.0085')); _sst=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
for k_ in ('rumpf_v','rumpf_h'):
    X_=out[k_]['X']; W_=np.where(X_[...,0]>0,X_[:,-1:,0],-X_[:,:1,0]); t_=np.abs(X_[...,0])/np.maximum(W_,1e-6); y_,z_=X_[...,1],X_[...,2]; s_=np.sign(X_[...,0])
    a_=_sst(0.72,0.90,t_)*_sst(-0.43,-0.30,z_)*(1-_sst(-0.13,-0.045,z_)); g_=lambda y0,b: np.exp(-0.5*((y_-y0)/b)**2)
    m_=g_(-0.030+0.06*(z_+0.2)*s_+0.004*np.sin(z_*15),0.0125)*(1-0.5*_sst(-0.12,-0.36,z_))+0.85*g_(0.034-0.09*(z_+0.2)+0.004*np.sin(z_*12+1),0.0135)
    X_[...,0]-=s_*_ff*a_*m_; X_[...,0]+=s_*0.0025*a_*g_(0.0,0.012)*(t_<0.999)
for k_ in ('rumpf_v','rumpf_h'):   # Taille: Querkerben an der Seite in Laufrichtung des Stoffs glätten, sonst knickt der Umriss in der Schrägansicht
    X_=out[k_]['X']; n_=NS; B_=X_[:n_]; W_=np.where(B_[...,0]>0,B_[:,-1:,0],-B_[:,:1,0]); t_=np.abs(B_[...,0])/np.maximum(W_,1e-6); w_=ss(0.30,0.52,t_)*ss(-0.215,-0.16,B_[...,2])*(1-ss(0.05,0.10,B_[...,2])); G_=np.stack([gaussian_filter1d(B_[...,k],6.0,axis=0,mode='nearest') for k in range(3)],-1); G_[...,2]=B_[...,2]; X_[:n_]=B_+(G_-B_)*w_[...,None]
_B=out['rumpf_h']['X'][:NS]; _t=np.abs(_B[...,0])/np.maximum(np.where(_B[...,0]>0,_B[:,-1:,0],-_B[:,:1,0]),1e-6); _w=0.85*(1-ss(0.40,0.62,_t))*ss(-0.13,-0.07,_B[...,2])*(1-ss(0.07,0.13,_B[...,2])); _G=gaussian_filter1d(_B[...,1],6.0,axis=0,mode='nearest'); _B[...,1]+=(_G-_B[...,1])*_w   # Rückenlinie von der Seite ohne Kerbe
# Haltung: Rücken leicht hohl mit Schulterblättern, Brust vor, vorderer Saum fällt etwas nach vorn; oben leicht schmaler (Perspektive des Fotos)
_G=lambda z,m,b: np.exp(-0.5*((z-m)/b)**2); _hk=float(os.environ.get('TEE_HALTUNG','1.0'))
for k_,sg in (('rumpf_v',-1),('rumpf_h',1)):
    X=out[k_]['X']; z=X[...,2]; w=np.clip(np.abs(X[...,1]-0.005)/0.09,0,1)**1.3
    X[...,1]+=_hk*w*((0.004*_G(z,.20,.10)-0.0085*_G(z,-.12,.15)+0.002*_G(z,-.45,.12)) if sg>0 else (-0.003*_G(z,.10,.12)-0.004*ss(0.25,0.52,-z)))
for c_ in (0,-1): _m=0.5*(out['rumpf_v']['X'][:NS,c_]+out['rumpf_h']['X'][:NS,c_]); out['rumpf_v']['X'][:NS,c_]=_m; out['rumpf_h']['X'][:NS,c_]=_m
# Armloch als geschlossene Schlaufe glätten: unten und oben runder Bogen über die Naht hinweg, Verschiebung läuft in den Stoff aus
from scipy.spatial import cKDTree as _KD
from scipy.ndimage import gaussian_filter1d as _gs
_Xv,_Xh=out['rumpf_v']['X'],out['rumpf_h']['X']
def _uform(Z,T,Lg,l1=0.088):   # Armloch unten von der Seite gesehen als rundes U (Halbellipse) statt spitz
    Z=Z.copy(); yc=Z[0,1]; z0=Z[0,2]+0.0015
    for t_ in (T,Lg-T):
        k=np.where(t_<=l1)[0]; e=k[np.argmax(t_[k])]; a=abs(Z[e,1]-yc)*1.01; z1=Z[e,2]; q=np.clip(np.abs(Z[k,1]-yc)/a,0,1); xb=Z[k,0][np.argmax(np.abs(Z[k,0]))]; xc=Z[0,0]; ze=z1-(z1-z0)*(1-q**2.05)**(1/2.05); w=1-ss(0.050,l1,t_[k]); Z[k,2]+=(ze-Z[k,2])*w; s_=np.clip((Z[k,2]-z0)/0.066,0,1); xn=xc+(xb*0.996-xc)*(s_**1.15*(1-.35*s_*(1-s_))); w2=1-ss(0.066,0.088,t_[k]); xn=xn-xb*np.abs(Z[k,1]-yc)/2.2*1.15*(1-ss(0.10,1.0,s_)); Z[k,0]+=(xn-Z[k,0])*w2   # Umriss unten: langer weicher Rücksprung statt abstehendem Lappen
    g=lambda s: np.stack([_gs(Z[:,j],s/(Lg/len(Z)),mode='wrap') for j in range(3)],1); w=(1-ss(0.05,0.10,np.minimum(T,Lg-T)))[:,None]; Z=Z+(g(0.006)-Z)*w; tb=np.minimum(T,Lg-T); w=1-ss(0.10,0.17,tb); Z[:,0]+=(g(0.015)[:,0]-Z[:,0])*w; return Z
for c_ in (0,-1):
    a_,b_=_Xv[NS-1:,c_].copy(),_Xh[NS-1:,c_].copy(); n_=len(a_); P_=np.vstack([a_,b_[-2:0:-1]]); Lk=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P_,P_[:1]]),axis=0),axis=1))]; T_=np.linspace(0,Lk[-1],1200,endpoint=False); C_=np.stack([np.interp(T_,Lk,np.r_[P_[:,k],P_[0,k]]) for k in range(3)],1)
    du_=Lk[-1]/1200; gl=lambda A,mm: _gs(A,mm/1e3/du_,axis=0,mode='wrap'); f1=gl(C_,10); f1=f1+(f1-gl(f1,10)); f2=gl(C_,20)
    tb=np.minimum(T_,Lk[-1]-T_); tt=np.abs(T_-Lk[n_-1]); we=np.maximum(1-ss(0.020,0.075,tb),0.75*(1-ss(0.020,0.070,tt)))[:,None]; Z_=f1*(1-we)+f2*we; Z_=_uform(Z_,T_,Lk[-1]); V_=Z_-C_
    Vk=np.stack([np.interp(Lk[:-1],T_,V_[:,k],period=Lk[-1]) for k in range(3)],1); print('Armlochschlaufe: Ecke unten',(Vk[0]*1e3).round(1),'oben',(Vk[n_-1]*1e3).round(1),'max mm',round(float(np.linalg.norm(Vk,axis=1).max()*1e3),1))
    for X_ in (_Xv,_Xh):
        sg_=X_[...,0]*np.sign(P_[:,0].mean())>0.05; d_,i_=_KD(P_).query(X_,k=6); w_=1/(d_+1e-4)**2; f_=(Vk[i_]*w_[...,None]).sum(2)/w_.sum(2)[...,None]; X_+=f_*(sg_*np.exp(-(d_[...,0]/0.045)**2))[...,None]
# Schulter am Kragenansatz anheben, damit das Bündchen nicht als Stufe steht
_sn=_KD(seam); _su=_KD(np.vstack([_Xv[-1],_Xh[-1]])[np.abs(np.r_[_Xv[-1,:,0],_Xh[-1,:,0]])>0.06])
for X_ in (_Xv,_Xh):
    d_=_sn.query(X_)[0]; e_=_su.query(X_)[0]; X_[...,2]+=float(os.environ.get('TEE_HEB','0.0034'))*ss(0,0.005,d_)*(1-ss(0.012,0.070,d_))*(1-ss(0.010,0.040,e_))
# Schulterlinie zwischen Ärmelnaht und Kragen so gerade wie im Foto (vorher Buckel neben dem Kragen)
_Pt=out['rumpf_v']['P'][-1]
for rg in (np.arange(0,i0+1),np.arange(i1,_Xv.shape[1])[::-1]):   # Ärmelnaht -> Kragen
    xx_=np.abs(_Xv[-1,rg,0]); zp=(Y0-_Pt[rg,1])/K/CA; o_=np.argsort(np.abs(_Pt[rg,0]-X0)); zt=np.interp(xx_,np.sort(np.abs(_Pt[rg,0]-X0)/K),zp[o_]); s_=(xx_-xx_[0])/(xx_[-1]-xx_[0]); o0=_Xv[-1,rg,2]-zt; dz=o0[0]*(1-s_)+o0[-1]*s_-o0; dz=gaussian_filter1d(dz,1.5,mode='nearest'); dz[[0,-1]]=0; print('Schulter gerade mm',(dz*1e3).round(1)[::6])
    for X_ in (_Xv,_Xh):
        r_=np.linalg.norm(X_[:,rg]-X_[-1:,rg],axis=2); X_[:,rg,2]+=dz[None]*np.exp(-(r_/0.045)**2)
# Seite: die erste Masche war 15 bis 28 mm breit und knickte um 14 Grad -> Maschen gleichmäßig verteilen und den Querschnitt über die Seitennaht hinweg rund ziehen
_m=14; _nr=len(_Xv)
for sd in (0,1):
    ix=np.arange(_m+1) if sd==0 else _Xv.shape[1]-1-np.arange(_m+1); grr=0
    for r_ in range(_nr-6):
        ws=float(1-ss(NS-24,NS-4,r_)); wg=ws
        if ws<=0.01: continue
        A_={k:{q:out[k][q][r_,ix].copy() for q in ('P','Ph','D','X') if np.ndim(out[k][q])>=2 and np.shape(out[k][q])[:2]==np.shape(out[k]['X'])[:2]} for k in ('rumpf_v','rumpf_h')}
        L_={}
        for k in A_:
            p_=A_[k]['X']; l_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p_,axis=0),axis=1))]; L_[k]=(l_,l_+ws*(np.linspace(0,l_[-1],_m+1)-l_))
        lv,nv=L_['rumpf_v']; lh,nh=L_['rumpf_h']; lg=np.r_[-lh[::-1],lv[1:]]; pg=np.vstack([A_['rumpf_h']['X'][::-1],A_['rumpf_v']['X'][1:]]); sf=np.arange(lg[0],lg[-1]+1e-9,0.0005); Q_=np.stack([np.interp(sf,lg,pg[:,k]) for k in range(3)],1)
        if wg>0.01:
            R_=np.stack([gaussian_filter1d(Q_[:,k],16,mode='nearest') for k in range(3)],1); R_=R_+(R_-np.stack([gaussian_filter1d(R_[:,k],16,mode='nearest') for k in range(3)],1)); f_=np.minimum(1,np.minimum(sf-sf[0],sf[-1]-sf)/0.018)[:,None]*wg; j0=int(np.argmin(abs(sf))); R_[:,2]=Q_[:,2]; d_=(R_-Q_)*f_; d_-=d_[j0]*np.exp(-(sf/0.012)**2)[:,None]*0; Q_=Q_+d_; grr=max(grr,float(abs(d_).max()))
        for k,(l_,n_),g_ in (('rumpf_v',(lv,nv),1),('rumpf_h',(lh,nh),-1)):
            for q,w_ in A_[k].items():
                if q=='X': out[k][q][r_,ix]=np.stack([np.interp(g_*n_,sf,Q_[:,c]) for c in range(3)],1)
                else: w2=w_.reshape(_m+1,-1); out[k][q][r_,ix]=np.stack([np.interp(n_,l_,w2[:,c]) for c in range(w2.shape[1])],1).reshape(w_.shape)
        m_=0.5*(out['rumpf_v']['X'][r_,ix[0]]+out['rumpf_h']['X'][r_,ix[0]])
        if r_<NS: out['rumpf_v']['X'][r_,ix[0]]=out['rumpf_h']['X'][r_,ix[0]]=m_
        else: out['rumpf_v']['X'][r_,ix[0]]=A_['rumpf_v']['X'][0]; out['rumpf_h']['X'][r_,ix[0]]=A_['rumpf_h']['X'][0]
    print('Seite gerundet mm',round(grr*1e3,1))
# Der Umriss des Fotos (Bauch an der Taille) lief als waagerechtes Band um die ganze Seite -> Umriss bleibt, daneben läuft die Falte schräg aus
for sd,s_ in ((0,-1),(-1,1)):
    c_=_Xv[:NS,sd]; o_=np.argsort(c_[:,2]); zz=np.linspace(c_[:,2].min(),c_[:,2].max(),800); xx=np.interp(zz,c_[o_,2],np.abs(c_[o_,0])); dz_=zz[1]-zz[0]; dv=xx-gaussian_filter1d(xx,0.050/dz_,mode='nearest'); dv*=ss(-0.415,-0.36,zz)*(1-ss(0.02,0.10,zz)); print('Taille Falten mm',round(float(np.abs(dv).max()*1e3),1))
    for X_ in (_Xv,_Xh):
        B_=X_[:NS]; ax_=B_[...,0]*s_; W_=np.maximum(B_[:,[sd],0]*s_,1e-6); w_=ss(0.45,0.80,ax_/W_); yy=B_[...,1]-B_[:,[sd],1]; vor_=np.interp(B_[...,2]+0.55*yy,zz,dv)*np.exp(-(yy/0.050)**2)-np.interp(B_[...,2],zz,dv); B_[...,0]+=s_*vor_*w_
# umgeklappte Maschen neben dem Kragen entwirren (sonst heller Fleck)
for k in ('rumpf_v','rumpf_h'):
    X_=out[k]['X']
    for it in range(40):
        a_=X_[1:,:-1]-X_[:-1,:-1]; b_=X_[:-1,1:]-X_[:-1,:-1]; c_=X_[1:,1:]-X_[1:,:-1]; e_=X_[1:,1:]-X_[:-1,1:]; fl=np.zeros(X_.shape[:2]); mit=np.sign(np.median(np.cross(b_,a_)[...,1]))
        n1=np.cross(b_,a_); n2=np.cross(c_,e_); n1/=np.linalg.norm(n1,axis=2,keepdims=True)+1e-15; n2/=np.linalg.norm(n2,axis=2,keepdims=True)+1e-15; md=np.stack([gaussian_filter(n1[...,c],3) for c in range(3)],-1); md/=np.linalg.norm(md,axis=2,keepdims=True)+1e-9; bad=((n1*md).sum(-1)<.75)|((n2*md).sum(-1)<.75); bad[:NS+12]=0; bad[-9:]=0; bad[:,:8]=0; bad[:,-8:]=0
        if it in (0,39): print(k,'Maschen verdreht',int(bad.sum()),[(int(i),int(j)) for i,j in np.argwhere(bad)][:12])
        if not bad.any(): print(k,'entwirrt nach',it); break
        fl[:-1,:-1]+=bad; fl[1:,:-1]+=bad; fl[:-1,1:]+=bad; fl[1:,1:]+=bad; w_=np.clip(gaussian_filter((fl>0).astype(float),1.5)*3,0,1); w_[-6:]=0; w_[:,[0,-1]]=0; w_[0]=0
        for _ in range(3): X_+=(0.25*(np.roll(X_,1,0)+np.roll(X_,-1,0)+np.roll(X_,1,1)+np.roll(X_,-1,1))-X_)*w_[...,None]
# Stoff neben der Kragennaht: fiel auf den ersten Millimetern 5 bis 7 mm steil ab (Spalt unter dem Kragen von der Seite) -> flach auslaufen lassen
from scipy.interpolate import griddata as _gd
_Va=np.vstack([out['rumpf_v']['X'].reshape(-1,3),out['rumpf_h']['X'].reshape(-1,3)]); _A=0.034; _bf=np.full(len(seam),np.nan)
for i_ in range(len(seam)):
    q_=_Va-seam[i_]; t_=np.cross(nor[i_],_du[i_]); u_=-(q_@_du[i_]); b_=q_@nor[i_]; c_=q_@t_; m_=(np.abs(u_-_A)<.03)&(np.abs(c_)<.03)&(np.abs(b_)<.06)
    if m_.sum()>9: _bf[i_]=_gd(np.c_[u_,c_][m_],b_[m_],[(_A,0.)])[0]
_ok=np.isfinite(_bf); _ix=np.arange(len(seam)); _bf=gaussian_filter1d(np.interp(_ix,_ix[_ok],_bf[_ok],period=len(seam)),4,mode='wrap'); print('Stoff am Kragen, Ziel mm',(_bf*1e3).round(0)[::12])
for X_ in (out['rumpf_v']['X'],out['rumpf_h']['X']):
    d_,i_=_KD(seam).query(X_,k=3); w_=1/(d_+5e-4)**2; w_/=w_.sum(-1,keepdims=True); n_=(nor[i_]*w_[...,None]).sum(2); q_=((X_[:,:,None]-seam[i_])*w_[...,None]).sum(2); u_=-(((X_[:,:,None]-seam[i_])*_du[i_]).sum(-1)*w_).sum(-1); b_=(q_*n_).sum(-1); z_=(_bf[i_]*w_).sum(-1)*np.clip(u_/_A,0,1)**0.85
    h_=np.maximum(z_-b_,0)*(1-ss(0.022,_A,u_))*ss(-0.001,0.001,u_)*(d_[...,0]<0.05); h_=gaussian_filter1d(gaussian_filter1d(h_,1.0,axis=0,mode='nearest'),1.0,axis=1,mode='nearest')*ss(0,0.0015,d_[...,0]); X_+=n_*(h_-0.0009*np.exp(-(d_[...,0]/0.0055)**2))[...,None]; print('gehoben max mm',round(float(h_.max()*1e3),1))
_su=np.r_[0:i0+1,i1:out['rumpf_v']['X'].shape[1]]; _m=0.5*(out['rumpf_v']['X'][-1,_su]+out['rumpf_h']['X'][-1,_su]); out['rumpf_v']['X'][-1,_su]=_m; out['rumpf_h']['X'][-1,_su]=_m   # Schulternaht deckungsgleich
_eng=lambda z: 1-float(os.environ.get('TEE_ENG','0.028'))*ss(-0.22,0.34,z)
for A in (out['rumpf_v']['X'],out['rumpf_h']['X'],KR,seam): A[...,0]*=_eng(A[...,2])
np.savez(os.environ.get('TEE_AUS','form.npz'),kragen=KR,kragen_ph=kph,prof=np.array(prof),nf=nf,u=u,v=v,NS=NS,NA=NA,NU=NU,NQ=NQ,i0=i0,i1=i1,seam=seam,kdir=_du,knor=nor,
  **{k+'_'+q:w[q] for k,w in out.items() for q in ('P','Ph','D','X')})
for k,w in out.items(): print(k,w['X'].shape,'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%tuple(f(w['X'][...,i]) for i in range(3) for f in (np.min,np.max)))
print('Hals vorn y',round(float(Nf[:,1].min()),3),'hinten',round(float(Nb[:,1].max()),3))
