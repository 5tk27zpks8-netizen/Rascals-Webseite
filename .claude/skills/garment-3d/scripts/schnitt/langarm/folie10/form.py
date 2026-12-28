# Sweater mit langen Ärmeln aus zwei Katalogfotos (vorn, hinten): Kanten gemessen, Tiefe als Lösung einer Membran-Gleichung (D² linear am Rand),
# Halsausschnitt mit fester Tiefe, Bund und Bündchen folgen der gemessenen Breite. Gleiche Netznamen wie bei den Shirts (netz.py, bau.py).
import numpy as np, os, cv2, falten_arm
from PIL import Image
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree as KD
import scipy.sparse as sp, scipy.sparse.linalg as sl
K=870.; X0=544.; Y0=518.; c=1088.; E_=lambda k,d: float(os.environ.get(k,d))
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
class C:
    def __init__(s,P): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; s.f=PC(L[k]/L[-1],P[k],axis=0)
    def __call__(s,t): return s.f(np.clip(t,0,1))
def mask(n): return np.array(Image.open(n+'_rgba.png').split()[-1])>127
def glatt(x,s): q=min(int(3*s),len(x)-1); return gaussian_filter1d(np.pad(x,q,mode='reflect',reflect_type='odd'),s)[q:len(x)+q]
def kante(a,y0,y1,s,step=8): ys=np.arange(y0,y1+1); x=glatt(np.array([np.where(a[y])[0][0 if s<0 else -1] for y in ys],float),5); i=np.unique(np.r_[np.arange(0,len(ys),step),len(ys)-1]); return np.c_[x[i],ys[i]]
def oben(a,x0,x1,step=8): xs=np.arange(x0,x1+1); y=glatt(np.array([np.where(a[:,x])[0][0] for x in xs],float),5); i=np.unique(np.r_[np.arange(0,len(xs),step),len(xs)-1]); return np.c_[xs[i],y[i]]
af,ab=mask('front'),mask('back'); F,B={},{}
exec(open('masse.py').read())
F0=dict(F); Fo=dict(F)   # Ärmel innen 2,5 Pixel unter den Rumpf schieben, sonst blitzt am Berührungsrand der Hintergrund durch
for _s,_v in (('L',1),('R',-1)): _p=F['in'+_s].copy(); _p[:,0]+=_v*2.5*ss(345,420,_p[:,1])*(1-ss(560,592,_p[:,1])); F['in'+_s]=_p
def schmal(P,q=0.0):   # Schultern: Rückenfoto rund 5 % schmaler als das Vorderfoto, die Form liegt dazwischen (Fotolage der Textur bleibt)
    P=np.array(P,float); w=ss(170,265,np.abs(P[...,0]-X0))*ss(70,120,P[...,1])*(1-ss(205,312,P[...,1])); P[...,0]-=np.sign(P[...,0]-X0)*q*w; return P
for _k in ('armL','armR','shL','shR','outL','outR'): F[_k]=schmal(F[_k])
_h0=F['hemP']-np.c_[np.zeros(len(F['hemP'])),8.5*np.clip(1-np.abs((F['hemP'][:,0]-541.4)/235.7)**2.2,0,1)]   # Saummitte leicht angehoben, sonst hängt sie im Blick von oben durch
# ---- Raster
co=lambda n: 0.5-0.5*np.cos(np.linspace(0,np.pi,n))
NS,NA,NU,NQ=176,46,190,160; UN=(0.32,0.68)
def dicht(n,m,k,b):   # Zeilen gleichmäßig, um die Bund- bzw. Bündchennaht (Lage m, Breite b) k-mal so dicht
    x=np.linspace(0,1,4001); w=1+(k-1)*np.exp(-np.abs((x-m)/b)**4); c_=np.r_[0,np.cumsum(0.5*(w[1:]+w[:-1]))]; r=np.interp(np.linspace(0,c_[-1],n),c_,x); r[0],r[-1]=0,1; return r
tS=dicht(NS,0.112,4.0,0.032); qA=dicht(NQ,0.911,4.0,0.036); tA=0.76*co(NA)+0.24*np.linspace(0,1,NA); u=0.65*co(NU)+0.35*np.linspace(0,1,NU); hS=0.80; v=np.r_[tS*hS,hS+(1-hS)*tA[1:]]
def coons(b,t,l,r,u,v): U=u[None,:,None]; V=v[:,None,None]; return (1-V)*b[None]+V*t[None]+(1-U)*l[:,None]+U*r[:,None]-((1-U)*(1-V)*b[0]+U*(1-V)*b[-1]+(1-U)*V*t[0]+U*V*t[-1])
def nach_y(P,ys):   # Punkte einer Kante bei gegebenen Höhen, damit Bundnaht links und rechts in derselben Zeile liegt
    P=np.array(P); o=np.argsort(P[:,1]); return np.c_[PC(P[o,1],P[o,0])(ys),ys]
def rumpf(Q,hals):
    L_=[]
    for s in 'LR': P=np.array(Q['side'+s]); ys=P[0,1]+(P[-1,1]-P[0,1])*tS; L_.append(np.vstack([nach_y(P,ys),C(Q['arm'+s])(tA)[1:]]))
    a,b=UN; T=np.where((u<a)[:,None],C(Q['shL'])(u/a),np.where((u>b)[:,None],C(Q['shR'])((u-b)/(1-b)),C(hals)((u-a)/(b-a))))
    t_=np.clip((u-a)/(b-a),0,1)[:,None]; nl,nr=C(hals)(0.),C(hals)(1.); T0=np.where(((u>=a)&(u<=b))[:,None],nl*(1-t_)+nr*t_,T); T1=np.stack([gaussian_filter1d(T0[:,k],5,mode='nearest') for k in (0,1)],1); T1[[0,-1]]=T[[0,-1]]
    return coons(C(Q['hem'])(u),T1,L_[0],L_[1],u,v)+(T-T1)[None]*(v**5)[:,None,None]
def aermel(Q,s):   # Zeilen: Armloch -> Bündchen; Spalten: Schulter (außen) -> Achsel (innen). Innen und außen auf gleicher Höhe geführt
    p=1-tA[::-1]; q=qA; arm=C(Q['arm'+s])(1-p); cuf=C(Q['cuf'+s])(p); o,i=np.array(Q['out'+s]),np.array(Q['in'+s]); w_=ss(0,0.55,q)
    lo,li=[np.hypot(*np.diff(P,axis=0).T).sum() for P in (o,i)]
    def zeile(P): d=C(P)(np.linspace(0,1,2000)); y=np.maximum.accumulate(d[:,1]+np.arange(2000)*1e-6); return d,y
    do,yo=zeile(o); di,yi=zeile(i); ya=yo[0]+(yo[-1]-yo[0])*q; yb=yi[0]+(yi[-1]-yi[0])*q; yb=yb*(1-w_)+(ya+(yi[-1]-yo[-1])*q)*w_; yb=np.maximum.accumulate(yb)
    g=lambda d,y,z: np.stack([np.interp(z,y,d[:,k]) for k in (0,1)],1); O,I=g(do,yo,ya),g(di,yi,yb); O[0],I[0]=arm[0],arm[-1]; O[-1],I[-1]=cuf[0],cuf[-1]
    return coons(arm,cuf,O,I,p,q)
nb=np.array(B['neckP'])[::-1]*[-1,1]+[c,0]; _a=np.linspace(0,1,len(nb))[:,None]; nb=nb+(F['NL']-nb[0])*(1-_a)+(F['NR']-nb[-1])*_a   # Rückenausschnitt auf die Schulterpunkte des Vorderbilds gelegt
tb=np.array(B['topb'])[::-1]*[-1,1]+[c,0]; tb=tb+np.interp(tb[:,0],[c-B['NR'][0],c-B['NL'][0]],[F['NL'][0]-(c-B['NR'][0]),F['NR'][0]-(c-B['NL'][0])])[:,None]*[1,0]
# ---- Tiefe: D² löst Δ(D²) = -2k², 0 an Seiten, Schultern und Ärmelkanten, frei an Bund und Bündchen, am Hals feste Tiefe
BV,BH=E_('BV',0.092),E_('BH',0.066); XC,XA=0.5*(F['NL'][0]+F['NR'][0]),0.5*(F['NR'][0]-F['NL'][0]); ov=lambda x,xc=XC,xa=XA,e=2.2: np.maximum(1-np.abs(np.clip((x-xc)/xa,-1,1))**e,0)**(1/e)
KT={-1:E_('KTV',0.52),1:E_('KTH',0.46)}; KA=E_('KA',0.84); yA=0.5*(F['AL'][1]+F['AR'][1]); R=0.5
def feld(hals,sg,b):
    H,W=int(1000*R),int(1088*R); d=lambda k,n=160: C(F[k])(np.linspace(0,1,n)); nk=C(hals)(np.linspace(0,1,200)); lab=np.zeros((H,W),np.int32); f=lambda P,k: cv2.fillPoly(lab,[np.round(P*R*16).astype(np.int32)],k,shift=4)
    for s,k in (('L',2),('R',3)): f(np.vstack([d('arm'+s)[::-1],d('in'+s,400),d('cuf'+s)[::-1],d('out'+s,400)[::-1]]),k)
    f(np.vstack([d('hem'),d('sideR',400),d('armR'),d('shR')[::-1],nk[::-1],d('shL')[::-1],d('armL')[::-1],d('sideL',400)[::-1]]),1)
    op=np.zeros((H,W),np.uint8)
    for P in (d('hem'),d('cufL'),d('cufR')): cv2.polylines(op,[np.round(P*R*16).astype(np.int32)],False,1,thickness=5,shift=4)
    loch=np.zeros((H,W),np.uint8); cv2.fillPoly(loch,[np.round(np.vstack([nk,[[F['NR'][0],0],[F['NL'][0],0]]])*R*16).astype(np.int32)],1,shift=4); loch=(loch>0)&(lab==0)
    yy,xx=np.mgrid[0:H,0:W]; px,py=(xx+.5)/R,(yy+.5)/R; ev=(b*ov(nk[:,0])*K)**2; fest=np.zeros((H,W)); fest[loch]=ev[KD(nk).query(np.c_[px[loch],py[loch]])[1]]
    kk=np.where((lab==1)&(py>yA),KT[sg],np.where((lab>1)&(py>yA),KA,KT[sg]+(KA-KT[sg])*ss(215,345,np.abs(px-X0)))); kk=gaussian_filter(kk,3)
    idx=-np.ones((H,W),int); ys,xs=np.where(lab>0); n=len(ys); idx[ys,xs]=np.arange(n); I_=np.arange(n); rows,cols,vals,dg,rh=[],[],[],np.zeros(n),2*kk[ys,xs]**2/R/R
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        a,b_=np.clip(ys+dy,0,H-1),np.clip(xs+dx,0,W-1); j=idx[a,b_]; same=(j>=0)&((lab[a,b_]==lab[ys,xs])|(((ys+.5)/R<yA)&((a+.5)/R<yA))); free=(j<0)&(op[a,b_]>0); rows.append(I_[same]); cols.append(j[same]); vals.append(-np.ones(same.sum())); dg+=np.where(free,0,1); rh+=np.where((j<0)&loch[a,b_],fest[a,b_],0)
    M=sp.csr_matrix((np.r_[np.concatenate(vals),dg],(np.r_[np.concatenate(rows),I_],np.r_[np.concatenate(cols),I_])),shape=(n,n)); G=fest.copy(); G[ys,xs]=sl.spsolve(M.tocsc(),rh)
    from scipy.ndimage import distance_transform_edt as edt
    Gs={}
    for k in (1,2,3):
        gut=(lab==k)|((lab>0)&(py<yA))|loch; ix=edt(~gut,return_distances=False,return_indices=True); nah=cv2.dilate(op,np.ones((15,15),np.uint8))>0; Gs[k]=np.where(gut,G,np.where(nah,G[ix[0],ix[1]],0))
    return Gs
nullk={1:np.vstack([C(F['sideL'])(np.linspace(0,1,24000)),C(F['sideR'])(np.linspace(0,1,24000)),C(F['shL'])(np.linspace(0,1,15000)),C(F['shR'])(np.linspace(0,1,15000))])}
for s,k in (('L',2),('R',3)): nullk[k]=np.vstack([C(F['out'+s])(np.linspace(0,1,26000)),C(F['in'+s])(np.linspace(0,1,24000)),C(F['sh'+s])(np.linspace(0,1,15000))])
nullk[1]=np.vstack([nullk[1],C(F['outL'])(np.linspace(0,1,26000))[:2000],C(F['outR'])(np.linspace(0,1,26000))[:2000]])
def tiefe(Gs,P,k,d0=9.):
    w0=200. if k==1 else 85.
    # nahe der Nullkante entlang der Normalen extrapoliert: glatte Rundung ohne Pixelstufen
    p=P.reshape(-1,2); d,i=KD(nullk[k]).query(p); r=(p-nullk[k][i]); r=r/np.maximum(d,1e-6)[:,None]; q=np.where((d<d0)[:,None],nullk[k][i]+r*d0,p); g=map_coordinates(Gs[k],[q[:,1]*R-.5,q[:,0]*R-.5],order=1,mode='nearest'); g=np.where(d<0.03,0,np.where(d<d0,g*d/d0*(2*w0-d)/(2*w0-d0),g)); return g.reshape(P.shape[:2])
def falten(n):
    I=np.array(Image.open(n+'.png').convert('RGB')).astype(np.float32).mean(-1); a=mask(n); pm=cv2.dilate((np.load('printmask_'+n+'.npy')>0.5).astype(np.uint8),np.ones((19,19)))>0; w=((cv2.erode(a.astype(np.uint8),np.ones((5,5)))>0)&~pm).astype(np.float32); g=lambda q: gaussian_filter(I*w,q)/np.maximum(gaussian_filter(w,q),1e-3); b=(g(5.5)-g(30))/(g(30)+4)*np.clip(gaussian_filter(w,6)*1.6-0.6,0,1); return np.clip(b,-0.45,0.45)
HF,HB=falten('front'),falten('back'); smp=lambda A,P: map_coordinates(A,[P[...,1],P[...,0]],order=1,mode='nearest')
NZ=np.load('naht.npz')
def naht(name,Ph):   # Höhe der Bund-/Bündchennaht im Foto, an den Seiten vorn und hinten gleich
    b='front' if '_v' in name else 'back'; k='r' if name.startswith('rumpf') else ('L' if name.endswith('L') else 'R') if b=='front' else ('R' if name.endswith('L') else 'L'); z=NZ[b+'_'+k]; x=Ph[...,0]; y=np.interp(x,z[:,0],z[:,1]); e=881. if k=='r' else np.interp(np.abs(x-544.),[255,362],[913.,925.] if b=='front' else [901.,915.]); m=14.; w=ss(0,m,np.minimum(x-z[0,0],z[-1,0]-x)); return e+(y-e)*w
yc=lambda P: 0.020*ss(0.05,0.46,(Y0-P[...,1])/K)-0.030*ss(270,420,np.abs(P[...,0]-X0))*ss(420,960,P[...,1])
out={}; GV,GH=feld(F['neck'],-1,BV),feld(nb,1,BH); Fb=dict(F); bf,bb,bbf=rumpf(Fo,F['neck']),rumpf(dict(F,hem=F['hemP']),nb),rumpf(B,B['neck']); bfP=rumpf(dict(F,hem=F['hemP']),F['neck'])
def teil(name,P,Ph,Gs,H,sg):
    ru=name.startswith('rumpf'); k=1 if ru else 2 if name.endswith('L') else 3; Eq=tiefe(Gs,P,k); n=len(P)
    if ru: Eq[:NS,[0,-1]]=0; Eq[-1,(u<=UN[0])|(u>=UN[1])]=0
    else: Eq[1:]=gaussian_filter1d(Eq,3.2,axis=0,mode='nearest')[1:]; Eq[1:,[0,-1]]=0; Eq[0,0]=0; Eq[0,-1]=0
    D=np.sqrt(np.maximum(Eq,0))/K; y=P[...,1]; ran=np.clip(D/0.035,0,1)
    if ru:   # Bund: schmaler als der Rumpf darüber, mit kleiner Kehle an der Naht
        ny=lambda y0,b: np.exp(-0.5*((y-y0)/b)**2); w_=P[:,-1,0]-P[:,0,0]; r_=w_/gaussian_filter1d(w_,30,mode='nearest'); D=D*(1-0.055*ss(-26,12,Ph[...,1]-naht(name,Ph)))
        h=E_('AMP',0.019)*smp(H,Ph)*ran*(1-ss(-6,3,Ph[...,1]-naht(name,Ph)))*(1-ss(0.93,1.0,v))[:,None]
    else: h=E_('AMPA',0.0215)*smp(H,Ph)*ran*(1-ss(-6,3,Ph[...,1]-naht(name,Ph)))*ss(0.02,0.10,qA)[:,None]
    h=h*ss(0,0.05,D)
    S_=(Ph[...,1]-naht(name,Ph))/K   # Meter unter der Naht: Stoff bauscht sich darüber, Kehle an der Naht, Rippe setzt dünner an
    rel=0.0020*np.exp(-0.5*((S_+0.022)/0.017)**2)-0.0012*np.exp(-0.5*(S_/0.0025)**2)+0.0009*np.exp(-0.5*((S_-0.012)/0.008)**2); lg_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[NS//2 if ru else n//2],axis=0),axis=1))]/K
    h=h*(1-0.55*np.exp(-0.5*((S_+0.012)/(0.055 if ru and sg<0 else 0.030))**2)*(1.35 if ru else 0.75))+rel*ran
    X=np.stack([(P[...,0]-X0)/K,sg*(D+h)+yc(P),(Y0-y)/K],-1); out[name]=dict(P=P,Ph=Ph,D=D+h,X=X,S=S_)
FR=lambda P: P[:,::-1]; teil('rumpf_v',bfP,bf,GV,HF,-1); teil('rumpf_h',bb,FR(bbf),GH,HB,1)
aL,aR=aermel(F,'L'),aermel(F,'R'); Fh=dict(F,cufL=F['cufhL'],cufR=F['cufhR']); aLh,aRh=aermel(Fh,'L'),aermel(Fh,'R'); teil('arm_vL',aL,aermel(F0,'L'),GV,HF,-1); teil('arm_vR',aR,aermel(F0,'R'),GV,HF,-1); teil('arm_hL',aLh,aermel(B,'R'),GH,HB,1); teil('arm_hR',aRh,aermel(B,'L'),GH,HB,1)
arows=np.arange(NS-1,NS-1+NA)[::-1]
for a_,b_ in (('rumpf_v','rumpf_h'),('arm_vL','arm_hL'),('arm_vR','arm_hR')):   # Bund- und Bündchennaht trifft sich an der Seitenlinie ohne Versatz
    m_=0.5*(out[a_]['S']+out[b_]['S']); w_=np.linspace(0,1,m_.shape[1]); w_=(1-ss(0.0,0.30,np.minimum(w_,1-w_)))[None]
    for q in (a_,b_): out[q]['S']=out[q]['S']*(1-w_)+m_*w_
# Falten der Ärmel laufen um die Außenseite herum: Höhe vorn und hinten abgelesen und dazwischen verbunden, Versatz nach außen
for sd,sx in (('L',-1),('R',1)):
    I_=[]
    for t,H_ in (('arm_v'+sd,HF),('arm_h'+sd,HB)):
        o_=out[t]; X=o_['X']; hh=smp(H_,o_['Ph']); c0=np.array([np.where(q>0.030)[0][0] if (q>0.030).any() else 8 for q in o_['D']]); c0=np.clip(gaussian_filter1d(c0.astype(float),5),3,18).astype(int); r=np.arange(len(X)); s=np.c_[np.zeros(len(X)),np.cumsum(np.linalg.norm(np.diff(X,axis=1),axis=2),1)]; I_.append((t,s,s[r,c0],gaussian_filter1d(np.stack([hh[r,np.minimum(c0+k,X.shape[1]-1)] for k in (2,5,8,11)]).mean(0),1.5)))
    n_=len(qA); r_=np.arange(n_)[:,None].astype(float); vf,vb=I_[0][3],I_[1][3]
    for (t,s,a0,_),g_ in zip(I_,(0,1)):
        q=np.clip(s/a0[:,None],0,1); lf=0.5*(1-q) if g_==0 else 1-0.5*(1-q); wl=ss(0,1,lf); sch=3.5*np.sin(np.pi*lf)*np.sin(r_/11.+(1.3 if sd=='L' else 0)); g1=map_coordinates(vf,[np.clip(r_+sch,0,n_-1)],order=1,mode='nearest'); g2=map_coordinates(vb,[np.clip(r_+sch,0,n_-1)],order=1,mode='nearest')
        o_=out[t]; hs=(1-ss(0.30,0.55,s/s[:,-1:]))*((g1*(1-wl)+g2*wl)+E_('FA',0.055)*falten_arm.hoehe(o_['S'],sd,lf))*(1-np.clip(o_['D']/0.035,0,1))*ss(0.04,0.14,qA)[:,None]*(1-ss(-0.045,-0.018,o_['S'])); o_['X'][...,0]+=sx*E_('AMPS',0.024 if sd=='L' else 0.027)*hs
for sd in 'LR':   # Außenkante vorn und hinten exakt gleich, sonst bleibt eine haarfeine Fuge
    a_,b_=out['arm_v'+sd]['X'],out['arm_h'+sd]['X']
    for c_ in (0,-1):
        if np.linalg.norm(a_[:,c_]-b_[:,c_],axis=1).max()<0.006: a_[:,c_]=b_[:,c_]=0.5*(a_[:,c_]+b_[:,c_])
for sd in 'LR':
    for w in 'vh':
        X=out['arm_'+w+sd]['X']; G_=np.stack([gaussian_filter1d(X[...,k],3.4,axis=1,mode='nearest') for k in range(3)],-1); c_=np.arange(X.shape[1]); w_=ss(2,9,np.minimum(c_,len(c_)-1-c_))[None,:,None]; X+=(G_-X)*w_
# Bündchenkante als ruhige, leicht geneigte Linie (der Höhenunterschied vorn/hinten im Foto ist zum Teil Perspektive)
for sd in 'LR':
    a_,b_=out['arm_v'+sd],out['arm_h'+sd]; R=np.concatenate([a_['X'][-1],b_['X'][-1][1:-1][::-1]]); A_=np.c_[np.ones(len(R)),R[:,:2]]; k_=np.linalg.lstsq(A_,R[:,2],rcond=None)[0]; _n=-E_('NEIG',.232); k_[0]+=(k_[2]-_n)*R[:,1].mean()+k_[1]*(1-E_('QUER',.0))*R[:,0].mean(); k_[2]=_n; k_[1]*=E_('QUER',.0); _ym=R[:,1].mean(); _yr=np.ptp(R[:,1])/2; _xm=R[:,0].mean(); _xr=np.ptp(R[:,0])/2; _au=np.sign(_xm)
    def _rand(P):   # vorn etwas höher, hinten tiefer, vorne außen tiefer: Öffnung von vorn sichtbar, schräg ein Bogen
        w=np.arctan2(_au*(P[:,0]-_xm)/_xr,(_ym-P[:,1])/_yr); g=lambda m,n: np.clip(np.cos(w-m),0,1)**n; return E_('VORN',.0015)*g(0,4)-E_('HINT',.0045)*g(np.pi,4)-E_('AUSSEN',.0032)*g(np.pi/4,2)
    print('Neigung',_n)
    for o_ in (a_,b_):
        X=o_['X']; zz=k_[0]+X[-1,:,0]*k_[1]+X[-1,:,1]*k_[2]+_rand(X[-1]); h_=X[:,:,2]-X[-1:,:,2]; w_=1-ss(0.012,0.075,h_); dz=(zz-X[-1,:,2])[None]; print('Bündchenkante',sd,'mm',(dz[0,::15]*1e3).round(1).tolist()); X[...,2]+=dz*w_
    _c=R[:,:2].mean(0)   # Kante leicht nach innen rollen: runde Ecken im Umriss
    for o_ in (a_,b_):
        X=o_['X']; h_=np.clip(1-(X[:,:,2]-X[-1:,:,2])/.017,0,1); _d=_c-X[...,:2]; _l=np.linalg.norm(_d,axis=-1,keepdims=True); X[...,:2]+=_d/_l*(E_('ROLL',.0045)*h_**2.4)[...,None]
    for _j in range(1,16):
        Rg=np.concatenate([a_['X'][-_j],b_['X'][-_j][1:-1][::-1]]); Gg=np.stack([gaussian_filter1d(Rg[:,k],3.0,mode='wrap') for k in range(3)],1); f_=np.clip((16-_j)/8.,0,1); Rg=Rg+(Gg-Rg)*f_; n1=a_['X'].shape[1]; a_['X'][-_j]=Rg[:n1]; b_['X'][-_j][1:-1]=Rg[n1:][::-1]; b_['X'][-_j][0]=Rg[0]; b_['X'][-_j][-1]=Rg[n1-1]
for sd,cx in (('L',0),('R',-1)):
    for w in 'vh': E=out['rumpf_'+w]['X'][arows,cx]; A_=out['arm_'+w+sd]['X']; d=E-A_[0]; A_+=d[None]*np.exp(-(qA/0.06)**2)[:,None,None]; print(sd,w,'Armloch Abweichung mm',round(float(np.abs(d).max()*1e3),2))
iu=(u>=UN[0]-1e-9)&(u<=UN[1]+1e-9); i0,i1=np.where(iu)[0][[0,-1]]
# ---- Kragen: Bündchen steht auf der Halsnaht, Oberkante aus den Fotos
nf,nb_=120,110; Xv,Xh=out['rumpf_v']['X'],out['rumpf_h']['X']; res=lambda Q,n: (lambda L: np.stack([np.interp(np.linspace(0,L[-1],n),L,Q[:,k]) for k in range(3)],1))(np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))])
for X_ in (Xv,Xh): pass
def heb(q,ref,b=0.030):   # Glätten senkt die Schulterpunkte ab, wo vorderer und hinterer Ausschnitt steil zusammenlaufen: dort auf die gemessene Höhe zurück
    o=q.copy()
    for i in (0,nf-1): o+=(ref[i]-q[i])*np.exp(-(np.linalg.norm(ref-ref[i],axis=1)/b)**2)[:,None]
    return o
sv,sh=res(Xv[-1,i0:i1+1],nf),res(Xh[-1,i0:i1+1],nb_)[::-1]; seam=np.vstack([sv,sh[1:-1]]); n=len(seam)
def tk(T,sg,b,m):   # Oberkante: Höhe und Breite aus dem Foto, Tiefe etwas kleiner als an der Naht
    T=np.array(T); xc,xa=0.5*(T[0,0]+T[-1,0]),0.5*(T[-1,0]-T[0,0]); p=C(T)(np.linspace(0,1,m)); return np.c_[(p[:,0]-X0)/K,sg*b*ov(p[:,0],xc,xa+0.5)+0.020,(Y0-p[:,1])/K]
Tv,Th=res(tk(F['topf'],-1,BV*E_('TOPV',0.80),900),nf),res(tk(tb,1,BH*E_('TOPH',0.82),900),nb_)[::-1]; Th[:,2]-=0.005*np.sin(np.linspace(0,np.pi,nb_))**2; top=np.vstack([Tv,Th[1:-1]])
gw=lambda q,s: np.stack([gaussian_filter1d(q[:,k],s,mode='wrap') for k in range(3)],1); top=gw(top,5); s2=gw(seam,4); _e=np.minimum(np.linalg.norm(seam-seam[0],axis=1),np.linalg.norm(seam-seam[nf-1],axis=1)); _w=np.exp(-(_e/0.022)**2)[:,None]; s2=heb(s2*(1-_w)+gw(seam,9)*_w,seam); ds=s2-seam; seam=s2
_bl=lambda X_: (lambda L: L/L[-1])(np.r_[0,np.cumsum(np.linalg.norm(np.diff(X_[-1,i0:i1+1],axis=0),axis=1))])   # Spalten sind an der Schulter breiter: nach Bogenlänge verteilen
for X_,d_ in ((Xv,np.stack([np.interp(_bl(Xv),np.linspace(0,1,nf),ds[:nf,k]) for k in range(3)],1)),(Xh,np.stack([np.interp(_bl(Xh),np.linspace(0,1,nb_),np.vstack([ds[nf-1:],ds[:1]])[::-1][:,k]) for k in range(3)],1))):
    fl=np.zeros((NU,3)); fl[i0:i1+1]=d_; fl[:i0]=d_[0]*np.exp(-(np.arange(i0)[::-1]/8.)**2)[:,None]; fl[i1+1:]=d_[-1]*np.exp(-(np.arange(NU-i1-1)/8.)**2)[:,None]; X_+=fl[None]*np.exp(-(np.arange(len(X_))[::-1]/8.)**2)[:,None,None]
sc=np.r_[np.arange(0,i0+1),np.arange(i1,NU)]; m_=0.5*(Xv[-1,sc]+Xh[-1,sc]); Xv[-1,sc]=Xh[-1,sc]=m_
for X_ in (Xv,Xh):   # Halsrand seitlich auf die natürliche Verlängerung des Stoffs legen, sonst steht eine Lippe ab
    c_=np.arange(NU); w_=np.exp(-(np.minimum(np.abs(c_-i0),np.abs(c_-i1))/14.)**4)*((c_>i0)&(c_<i1)); tv=(X_[-7]-X_[-13])/6; tu=np.gradient(X_[-7],axis=0); nn=np.cross(tu,tv); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
    ab=((X_[-1]-(X_[-7]+tv*5.))*nn).sum(1)*w_; ab=gaussian_filter1d(ab,1.5); print('Lippe mm',(ab[i0:i0+14]*1e3).round(1),(ab[i1-13:i1+1]*1e3).round(1)); X_[-7:]-=(ab[:,None]*nn)[None]*(np.linspace(0,1,7)**1.5)[:,None,None]
fein=lambda Rr: np.vstack([a_*(1-t)+b_*t for a_,b_ in zip(Rr[:-1],Rr[1:]) for t in np.linspace(0,1,24)[:,None]]); kv,kh=fein(Xv[-1,i0:i1+1]),fein(Xh[-1,i0:i1+1]); r0=np.vstack([res(kv,nf),res(kh[::-1],nb_)[1:-1]]); print('Halsrand mm',round(float(np.linalg.norm(r0-seam,axis=1).max()*1e3),2)); r1=r0
# Schulterpunkte: der Netzrand knickt dort zurück, sonst faltet sich der Kragen. Nur dort glätten, danach Punkte gleichmäßig verteilen.
_e=np.minimum(np.linalg.norm(r0-r0[0],axis=1),np.linalg.norm(r0-r0[nf-1],axis=1)); _w=np.exp(-(_e/0.026)**2)[:,None]
for _ in range(3): r1=r1*(1-_w)+gw(r1,5)*_w
r1=heb(r1,r0); r1=gw(r1,2)
r1=np.vstack([res(r1[:nf],nf),res(np.vstack([r1[nf-1:],r1[:1]]),nb_)[1:-1]])
_a=np.unwrap(np.arctan2(r1[:,1]-r1[:,1].mean(),r1[:,0]-r1[:,0].mean())); _da=np.diff(_a); print('Kragenlinie rückläufig',int((np.sign(_da)!=np.sign(np.median(_da))).sum()),'Abstand mm',round(float(np.sqrt(((r1[:,None]-r0[None])**2).sum(-1)).min(1).max()*1e3),2)); seam=r1
# Stoffrand auf dieselbe Linie ziehen, damit an den Schulterpunkten keine Spitze vorsteht
_f1=np.vstack([a_*(1-t)+b_*t for a_,b_ in zip(r1,np.roll(r1,-1,0)) for t in np.linspace(0,1,12)[:-1,None]])
for X_ in (Xv,Xh):
    d_=_f1[np.sqrt(((X_[-1,i0:i1+1][:,None]-_f1[None])**2).sum(-1)).argmin(1)]-X_[-1,i0:i1+1]
    fl=np.zeros((NU,3)); fl[i0:i1+1]=d_; fl[:i0]=d_[0]*np.exp(-(np.arange(1,i0+1)[::-1]/8.)**2)[:,None]; fl[i1+1:]=d_[-1]*np.exp(-(np.arange(1,NU-i1)/8.)**2)[:,None]
    X_+=fl[None]*np.exp(-(np.arange(len(X_))[::-1]/8.)**2)[:,None,None]
_m=0.5*(Xv[-1,sc]+Xh[-1,sc]); Xv[-1,sc]=Xh[-1,sc]=_m
# Delle unter dem Kragen seitlich auffüllen: letzte Reihen als weicher Bogen vom Kragenansatz auf den Stoff
_nr=12
for X_ in (Xv,Xh):
    c_=np.arange(NU); w_=np.exp(-(np.minimum(np.abs(c_-i0),np.abs(c_-i1))/13.)**4)[None,:,None]
    P0,P1=X_[-1],X_[-1-_nr]; T1=(X_[-1-_nr]-X_[-1-_nr-4])/4*_nr; T1*=np.minimum(1,np.linalg.norm(P0-P1,axis=1)/np.maximum(np.linalg.norm(T1,axis=1),1e-6))[:,None]
    _l=np.linalg.norm(np.diff(X_[-1-_nr:],axis=0),axis=2); t_=np.r_[np.zeros((1,NU)),np.cumsum(_l,0)]/np.maximum(_l.sum(0),1e-6); t_=t_[...,None]
    B_=P1*(2*t_**3-3*t_**2+1)+T1*(t_**3-2*t_**2+t_)+P0*(3*t_**2-2*t_**3)+(P0-P1)*(t_**3-t_**2)
    print('Delle mm',(np.linalg.norm(B_-X_[-1-_nr:],axis=2)*w_[...,0]).max().round(4)*1e3); X_[-1-_nr:]=X_[-1-_nr:]*(1-w_)+B_*w_
for X_ in (Xv,Xh):   # Maschen an den Kragenenden entspannen: keine Zacken
    for c_ in (i0,i1):
        a_,b_=c_-14,c_+15; r_=len(X_)-26; wz=np.clip(np.minimum(np.arange(26),9)/9.,0,1)[:,None]*np.clip((14.5-np.abs(np.arange(29)-14))/7.,0,1)[None]
        for _ in range(25): Q_=X_[r_-1:,a_-1:b_+1]; m_=0.25*(Q_[:-2,1:-1]+Q_[2:,1:-1]+Q_[1:-1,:-2]+Q_[1:-1,2:]); D_=m_-X_[r_:-1,a_:b_]; N_=np.cross(Q_[2:,1:-1]-Q_[:-2,1:-1],Q_[1:-1,2:]-Q_[1:-1,:-2]); N_/=np.linalg.norm(N_,axis=2,keepdims=True)+1e-12; D_-=0.93*(D_*N_).sum(2,keepdims=True)*N_; X_[r_:-1,a_:b_]+=D_*0.7*wz[:len(m_),:,None]
for X_ in (Xv,Xh):   # letzte Reihen seitlich ohne Umknicken in den Kragen laufen lassen
    c_=np.arange(NU); w_=np.exp(-(np.minimum(np.abs(c_-i0),np.abs(c_-i1))/14.)**4)*((c_>i0)&(c_<i1)); tv=(X_[-5]-X_[-10])/5; tu=np.gradient(X_[-5],axis=0); nn=np.cross(tu,tv); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; nn*=np.sign((nn*(X_[-5]-[0,0,0.40])).sum(1))[:,None]
    for k in range(1,5): ab=((X_[-5+k]-(X_[-5]+tv*k))*nn).sum(1); ab=np.maximum(ab+0.0002*k,0)*w_; X_[-5+k]-=ab[:,None]*nn
for X_ in (Xv,Xh):   # Schulterpunkte leicht absenken, sonst steht der Stoff als Spitze neben dem Kragen
    c_=np.arange(NU); k_=np.arange(len(X_))[::-1]; X_[...,2]-=E_('SPITZ',0.0015)*np.exp(-(np.minimum(np.abs(c_-i0)/np.where(c_>i0,1.2,4.),np.abs(c_-i1)/np.where(c_<i1,1.2,4.)))**2)[None]*np.exp(-(k_/5.)**2)[:,None]
_z0=Xv[-1,:,2].copy()
for X_ in (Xv,Xh):   # Schulterlinie auf den letzten 12 Spalten gleichmäßig in den Kragenfuß auslaufen lassen, sonst bleibt neben dem Kragen eine Kerbe
    k_=np.arange(len(X_))[::-1]; dz=np.zeros(NU)
    for i_,g_ in ((i0,-1),(i1,1)):
        q_=i_+g_*np.arange(13); za,zb=_z0[q_[12]],_z0[q_[0]]; t_=np.arange(13)/12.; m_=(_z0[q_[12]]-_z0[q_[12]+g_*4])/4*12; h_=zb*(2*t_**3-3*t_**2+1)+(zb-za)*-.5*(t_**3-2*t_**2+t_)+za*(3*t_**2-2*t_**3)-m_*(t_**3-t_**2); dz[q_]=0.7*(h_-_z0[q_])
    print('Schulterkerbe mm',(dz[i0-6:i0+1]*1e3).round(1)); X_[...,2]+=dz[None]*np.exp(-(k_/9.)**2)[:,None]
_fz=np.vstack([a_*(1-t)+b_*t for a_,b_ in zip(seam,np.roll(seam,-1,0)) for t in np.linspace(0,1,8)[:-1,None]]); _dz=np.repeat(top-seam,7,0); _cz=seam.mean(0)
for X_ in (Xv,Xh):   # Stoffrand 3 mm in den Kragen hineinführen, sonst bleibt seitlich ein haarfeiner Spalt
    q_=np.arange(i0+1,i1); j_=np.sqrt(((X_[-1,q_][:,None]-_fz[None])**2).sum(-1)).argmin(1); w_=np.clip(np.minimum(q_-i0,i1-q_)/4.,0,1)[:,None]; d_=_dz[j_]/np.linalg.norm(_dz[j_],axis=1,keepdims=True); e_=_cz-X_[-1,q_]; e_[:,2]=0; e_/=np.linalg.norm(e_,axis=1,keepdims=True); X_[-1,q_]+=w_*(d_*0.0025+e_*0.0025)
dirs=top-seam; tang=np.roll(seam,-1,0)-np.roll(seam,1,0); tang/=np.linalg.norm(tang,axis=1,keepdims=True); nor=np.cross(tang,dirs); nor/=np.linalg.norm(nor,axis=1,keepdims=True)+1e-9; cen=seam.mean(0); nor*=np.where(np.median((nor[:,:2]*(seam[:,:2]-cen[:2])).sum(1))<0,-1,1); nor=gw(nor,5); nor/=np.linalg.norm(nor,axis=1,keepdims=True); du=dirs/np.linalg.norm(dirs,axis=1,keepdims=True)
# ---- Stehkragen: offener Streifen von der linken Reißverschlusskante um den Nacken zur rechten
prof=[(-0.055,-0.0030),(-0.02,-0.0010),(0.012,0.0010),(0.05,0.0026),(0.10,0.0030),(0.17,0.0030),(0.26,0.0030),(0.36,0.0030),(0.46,0.0031),(0.56,0.0033),(0.66,0.0036),(0.75,0.0041),(0.83,0.0046),(0.90,0.0048),(0.95,0.0041),(0.985,0.0022),(1.0,-0.0012),(0.99,-0.0046),(0.96,-0.0068),(0.90,-0.0080),(0.80,-0.0084),(0.66,-0.0084),(0.50,-0.0084),(0.34,-0.0084),(0.18,-0.0084),(0.05,-0.0084),(-0.04,-0.0088),(-0.13,-0.0096),(-0.21,-0.0102)]; OBEN=16
def bogen(P): return np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
def stueck(P,q0,q1,n): L=bogen(P); return np.stack([np.interp(np.linspace(q0,q1,n),L,P[:,k]) for k in range(3)],1)
def bei_x(P,x): L=bogen(P); i=np.where(np.diff(np.sign(P[:,0]-x)))[0][0]; t=(x-P[i,0])/(P[i+1,0]-P[i,0]); return L[i]+t*(L[i+1]-L[i])
w_=lambda px: (px-X0)/K
def teilen(R_,xl,xr,n=64):   # Ring -> offener Streifen
    v_=R_[:nf]; h_=np.vstack([R_[nf-1:],R_[:1]]); a_,b_=bei_x(v_,w_(xl)),bei_x(v_,w_(xr)); return np.vstack([stueck(v_,a_,0,n),stueck(h_,bogen(h_)[-1],0,nb_)[1:-1],stueck(v_,bogen(v_)[-1],b_,n)])
KU=teilen(seam,F['zipL'][6][0],F['zipR'][6][0]); KO=teilen(top,F['zipL'][0][0],F['zipR'][0][0]); nK=len(KU); nv_=64
_heb=lambda y: .005*ss(-.045,.075,y)
_q=bogen(KU); _s0=ss(0.03,0.10,np.minimum(_q,_q[-1]-_q))[:,None]; KU=KU+(np.stack([gaussian_filter1d(KU[:,k],(8.,8.,14.)[k],mode='nearest') for k in range(3)],1)-KU)*_s0; KU[:,2]+=_heb(KU[:,1])
KO[:,0]*=1-.040*_s0[:,0]; KO[:,2]-=.0065*np.exp(-(np.minimum(_q,_q[-1]-_q)/.05)**2)
for X_ in (Xh,):
    _r=np.arange(len(X_)); X_[...,2]+=_heb(X_[...,1])*ss(len(X_)-60,len(X_)-8,_r)[:,None]*np.exp(-np.clip(np.abs(X_[...,0])-.13,0,9)**2/.03**2)
_a=np.linspace(0,1,41); _bow=[]
for _z in (F['zipL'],F['zipR']): _y=_z[6][1]+(_z[0][1]-_z[6][1])*_a; _bow.append((np.interp(_y,_z[:,1],_z[:,0])-(_z[6][0]+(_z[0][0]-_z[6][0])*_a))/K*1.15)
print('Bogen Zahnbahn mm',(_bow[0][20]*1e3).round(1),(_bow[1][20]*1e3).round(1)); _e0=np.exp(-(_q/.045)**2); _e1=np.exp(-((_q[-1]-_q)/.045)**2)
_bx=lambda a: np.interp(a,_a,_bow[0])*_e0+np.interp(a,_a,_bow[1])*_e1
_q=bogen(KU); _se=ss(0.02,0.115,np.minimum(_q,_q[-1]-_q)); _hi=np.exp(-((_q-_q[-1]/2)/0.05)**2)   # _se: 0 am Reißverschluss, 1 seitlich und hinten
pex=1+(2.6-0.9*_hi)*_se
def fuss(a):   # Grundfläche des Kragens: unten läuft er flach vom Hals weg, darüber steht er senkrecht
    h=1-(1-np.clip(a,0,1))**pex; g=(pex*a if a<0 else h) if np.ndim(a)==0 else h; P_=KU+(KO-KU)*np.stack([g,g,np.full(nK,a)],1); P_[:,0]+=_bx(np.clip(a,0,1)); return P_
gl_=lambda q,s_: np.stack([gaussian_filter1d(q[:,k],s_,mode='nearest') for k in range(3)],1); cen2=KU.mean(0); KN=[]
for a_ in np.linspace(0,1,41):
    da=(fuss(min(a_+.02,1))-fuss(max(a_-.02,0))); tg=np.gradient(fuss(a_),axis=0); n_=np.cross(tg,da); n_/=np.linalg.norm(n_,axis=1,keepdims=True)+1e-9; n_*=np.where(np.median((n_[:,:2]*(KU[:,:2]-cen2[:2])).sum(1))<0,-1,1); n_=gl_(n_,3); KN.append(n_/np.linalg.norm(n_,axis=1,keepdims=True))
KN=np.array(KN); no_=lambda a: KN[int(round(np.clip(a,0,1)*40))]
_unt=lambda a: KU+(KO-KU)*np.array([0,0,1.])*a
KR=np.array([(_unt(a) if (j>OBEN and a<0) else fuss(a))+no_(a)*b-(np.array([0,0,0.0010]) if j==0 else 0) for j,(a,b) in enumerate(prof)]).transpose(1,0,2)
# Schultergrat neben dem Kragen runden: Vorder- und Rückteil gemeinsam quer zur Schulterlinie glätten
for c0,g_ in ((i0,-1),(i1,1)):
    n_=22; co=np.array([c0+g_*k for k in range(0,34) if 0<c0+g_*k<NU-1]); St=np.concatenate([Xv[-n_:,co],Xh[-n_:-1,co][::-1]],0); L_=np.linalg.norm(St[n_-1][None]-St,axis=2); G_=St.copy()
    for _ in range(2): G_=np.stack([gaussian_filter1d(G_[...,k],2.4,axis=0,mode='nearest') for k in range(3)],-1)
    wr=np.exp(-(L_/.028)**4)*np.exp(-(np.arange(len(co))/20.)**2)[None]; d_=(G_-St)*wr[...,None]; d_=np.stack([gaussian_filter1d(d_[...,k],1.2,axis=1,mode='nearest') for k in range(3)],-1); d_[...,2]+=-.80*d_[n_-1:n_,:,2]*np.exp(-(L_/.050)**2); Xv[-n_:,co]+=d_[:n_]; Xh[-n_:-1,co]+=d_[n_:][::-1]; Xh[-1,co]=Xv[-1,co]
    for k in range(1,12):
        q=c0-g_*k; f_=np.exp(-(k/5.)**2); Xv[-n_:,q]+=d_[:n_,0]*f_; Xh[-n_:-1,q]+=d_[n_:,0][::-1]*f_; Xh[-1,q]+=d_[n_-1,0]*f_
    print('Schultergrat gesenkt mm',round(float(np.linalg.norm(d_,axis=2).max()*1e3),1))
# Fuß liegt auf dem Stoff: unterste Reihe steckt 1,5 mm darin, die nächsten setzen genau darauf auf
_A=[];_AN=[]
for X_,sg_ in ((Xv,-1),(Xh,1)):
    q=X_[-26:-1,i0-22:i1+23]; n_=np.cross(np.gradient(q,axis=1),np.gradient(q,axis=0)); n_/=np.linalg.norm(n_,axis=2,keepdims=True)+1e-12; n_*=np.where((n_*(q-np.array([0,0.01,0.30]))).sum(2,keepdims=True)<0,-1,1); n_=np.stack([gaussian_filter(n_[...,k],1.5,mode='nearest') for k in range(3)],-1)
    f_=lambda Q: (lambda R: np.stack([R[:,:-1]*(1-t)+R[:,1:]*t for t in np.linspace(0,1,5)[:-1]],2).reshape(-1,3))(np.vstack([Q[:-1]*(1-t)+Q[1:]*t for t in np.linspace(0,1,4)[:-1]])); _A.append(f_(q)); _AN.append(f_(n_))
_A=np.vstack(_A); _AN=np.vstack(_AN); _AN/=np.linalg.norm(_AN,axis=1,keepdims=True); _T=KD(_A)
_o=no_(0.3).copy(); _o[:,2]=0; _o/=np.linalg.norm(_o,axis=1,keepdims=True)
for j,(aus_,tief_) in enumerate(((.0062,-.0065),(.0042,-.0020),(.0020,.0011))):
    d_,k_=_T.query(KU+_o*aus_,k=40); g_=1/(d_+.0025)**2; g_/=g_.sum(1,keepdims=True); KR[:,j]=gl_((_A[k_]*g_[...,None]).sum(1)+(_AN[k_]*g_[...,None]).sum(1)*tief_,2.0)
for X_ in (Xv,Xh):   # Stoff innerhalb der Kragenlinie unter den Kragenfuß drücken, sonst sticht der Schultergrat durch den flach auslaufenden Kragen
    q=X_[-16:,i0-3:i1+4]; e_=np.arange(i0-3,i1+4); fu=.5*(KR[:,1]+KR[:,2]); d_,k_=KD(fu).query(q.reshape(-1,3)); k_=k_.reshape(q.shape[:2]); rel=q-fu[k_]; inn=(rel*_o[k_]).sum(-1); w_f=ss(.0004,-.0016,inn) if 0 else np.clip((-.0022-inn)/.0030,0,1); ziel_=np.minimum(q[...,2],fu[k_][...,2]-.0012+.25*np.minimum(inn,0)); q[...,2]=q[...,2]*(1-w_f)+ziel_*w_f
for j in (0,1,2,3): KR[:,j]+=(gl_(KR[:,j]-KU,7.)-(KR[:,j]-KU))*_se[:,None]   # Kragenfuß läuft ohne Stufe vom Rücken über die Schulter
KR[:,1]+=no_(.05)*.0004*_se[:,None]
KR[:,3]=.75*KR[:,3]+.25*(KR[:,2]+no_(.05)*.0012)
_w=lambda a: np.sin(np.pi*np.clip((a-.08)/.86,0,1))**1.2   # weiche Stauchfalten im Kragen, innen wie außen
for j,(a,b) in enumerate(prof):
    if j<4: continue
    KR[:,j]+=no_(a)*(_se*_w(a)*(.0019*np.sin(2*np.pi*(_q/.097+.55*a)+.9)+.0013*np.sin(2*np.pi*(_q/.061-.8*a)+2.1)+.0006*np.sin(2*np.pi*(_q/.29+1.4*a)+.4)))[:,None]
kph=np.zeros((nK,len(prof),3))
# ---- Reißverschluss: Bahn der Zähne = Kante von Kragen und Schlitz
from scipy.interpolate import LinearNDInterpolator as LN
_Ph=out['rumpf_v']['Ph']; _m=(np.abs(_Ph[...,0]-543)<80)&(_Ph[...,1]>150)&(_Ph[...,1]<420); _nx=np.cross(np.gradient(Xv,axis=1),np.gradient(Xv,axis=0)); _nx/=np.linalg.norm(_nx,axis=2,keepdims=True)+1e-12; _nx*=-np.sign(np.median(_nx[...,1])); _nx=np.stack([gaussian_filter(_nx[...,k],2) for k in range(3)],-1)
AUF,NRM=LN(_Ph[_m],Xv[_m]),LN(_Ph[_m],_nx[_m])
def bahn(z,ende):   # von oben (Kragen) nach unten (Schieber)
    aus_=[]; nn_=[]
    for a in np.linspace(1,0.10,24): e=fuss(a)[ende]; n_=no_(a)[ende]; aus_.append(e+n_*np.interp(a,[q for q,_ in prof[:14]],[q for _,q in prof[:14]])*.92); nn_.append(n_)
    y=np.linspace(186,z[-1][1],16); x=np.interp(y,z[:,1],z[:,0]); P_=AUF(np.c_[x,y]); N_=NRM(np.c_[x,y]); P=np.vstack([np.array(aus_),P_]); N_=np.vstack([np.array(nn_),N_]); L=bogen(P); q=np.linspace(0,L[-1],140); P=np.stack([np.interp(q,L,P[:,k]) for k in range(3)],1); N_=np.stack([np.interp(q,L,N_[:,k]) for k in range(3)],1); P=gl_(np.pad(P,((12,12),(0,0)),mode='reflect',reflect_type='odd'),4)[12:-12]; N_=gl_(N_,6); return P,N_/np.linalg.norm(N_,axis=1,keepdims=True)
ZL,NLz=bahn(F['zipL'],0); ZR,NRz=bahn(F['zipR'],-1); _y=np.linspace(216,372,120); ZM=AUF(np.c_[np.full(120,543.),_y]); NM=NRM(np.c_[np.full(120,543.),_y])
print('Reißverschluss Länge offen/zu mm',bogen(ZL)[-1]*1e3,bogen(ZM)[-1]*1e3)
np.savez(os.environ.get('TEE_AUS','form.npz'),kragen=KR,kragen_ph=kph,oben=OBEN,ku=KU,ko=KO,zl=ZL,zr=ZR,zm=ZM,nzl=NLz,nzr=NRz,nzm=NM,zmy=_y,prof=np.array(prof),nf=nf,u=u,v=v,NS=NS,NA=NA,NU=NU,NQ=NQ,i0=i0,i1=i1,seam=seam,kdir=du,knor=nor,**{k+'_'+q:w[q] for k,w in out.items() for q in ('P','Ph','D','X','S')})
for k,w in out.items(): print(k,w['X'].shape,'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%tuple(f(w['X'][...,i]) for i in range(3) for f in (np.min,np.max)))
if os.environ.get('PRUEF'):
    for sd,cx in (('L',0),('R',-1)):
        P=out['rumpf_v']['P'][arows,cx]; a=np.sqrt(np.maximum(tiefe(GV,P[None],1)[0],0))/K; b=np.sqrt(np.maximum(tiefe(GV,P[None],2 if sd=='L' else 3)[0],0))/K; print(sd,(a*1e3).round(0)[::4],(b*1e3).round(0)[::4])
    A_=out['arm_vR']; print(A_['X'][5:60:5,:6,1].round(4)); print(out['arm_hR']['X'][5:60:5,:6,1].round(4)); print(A_['P'][5:60:5,:3].round(1))
