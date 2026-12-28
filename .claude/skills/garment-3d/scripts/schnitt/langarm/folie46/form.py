# Sweater mit langen Ärmeln aus zwei Katalogfotos (vorn, hinten): Kanten gemessen, Tiefe als Lösung einer Membran-Gleichung (D² linear am Rand),
# Halsausschnitt mit fester Tiefe, Bund und Bündchen folgen der gemessenen Breite. Gleiche Netznamen wie bei den Shirts (netz.py, bau.py).
import numpy as np, os, cv2
from PIL import Image
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree as KD
import scipy.sparse as sp, scipy.sparse.linalg as sl
K=870.; X0=546.; Y0=518.; c=1088.; E_=lambda k,d: float(os.environ.get(k,d))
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
# ---- Raster
co=lambda n: 0.5-0.5*np.cos(np.linspace(0,np.pi,n))
NS,NA,NU,NQ=176,46,190,160; UN=(0.32,0.68)
def dicht(n,m,k,b):   # Zeilen gleichmäßig, um die Bund- bzw. Bündchennaht (Lage m, Breite b) k-mal so dicht
    x=np.linspace(0,1,4001); w=1+(k-1)*np.exp(-np.abs((x-m)/b)**4); c_=np.r_[0,np.cumsum(0.5*(w[1:]+w[:-1]))]; r=np.interp(np.linspace(0,c_[-1],n),c_,x); r[0],r[-1]=0,1; return r
tS=dicht(NS,0.126,4.0,0.030); qA=dicht(NQ,0.885,4.0,0.028); tA=co(NA); u=0.65*co(NU)+0.35*np.linspace(0,1,NU); hS=0.80; v=np.r_[tS*hS,hS+(1-hS)*tA[1:]]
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
nb=np.array(B['neck'])[::-1]*[-1,1]+[c,0]; _a=np.linspace(0,1,len(nb))[:,None]; nb=nb+(F['NL']-nb[0])*(1-_a)+(F['NR']-nb[-1])*_a   # Rückenausschnitt auf die Schulterpunkte des Vorderbilds gelegt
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
    b='front' if '_v' in name else 'back'; k='r' if name.startswith('rumpf') else ('L' if name.endswith('L') else 'R') if b=='front' else ('R' if name.endswith('L') else 'L'); z=NZ[b+'_'+k]; x=Ph[...,0]; y=np.interp(x,z[:,0],z[:,1]); e=874. if k=='r' else 867.; m=14.; w=ss(0,m,np.minimum(x-z[0,0],z[-1,0]-x)); return e+(y-e)*w
yc=lambda P: 0.020*ss(0.05,0.46,(Y0-P[...,1])/K)-0.030*ss(290,420,np.abs(P[...,0]-X0))*ss(420,900,P[...,1])
out={}; GV,GH=feld(F['neck'],-1,BV),feld(nb,1,BH); Fb=dict(F); bf,bb,bbf=rumpf(F,F['neck']),rumpf(F,nb),rumpf(B,B['neck'])
def teil(name,P,Ph,Gs,H,sg):
    ru=name.startswith('rumpf'); k=1 if ru else 2 if name.endswith('L') else 3; Eq=tiefe(Gs,P,k); n=len(P)
    if ru: Eq[:NS,[0,-1]]=0; Eq[-1,(u<=UN[0])|(u>=UN[1])]=0
    else: Eq[1:]=gaussian_filter1d(Eq,3.2,axis=0,mode='nearest')[1:]; Eq[1:,[0,-1]]=0; Eq[0,0]=0; Eq[0,-1]=0
    D=np.sqrt(np.maximum(Eq,0))/K; y=P[...,1]; ran=np.clip(D/0.035,0,1)
    if ru:   # Bund: schmaler als der Rumpf darüber, mit kleiner Kehle an der Naht
        ny=lambda y0,b: np.exp(-0.5*((y-y0)/b)**2); w_=P[:,-1,0]-P[:,0,0]; r_=w_/gaussian_filter1d(w_,30,mode='nearest'); D=D*(1-0.055*ss(-26,12,Ph[...,1]-naht(name,Ph)))
        h=E_('AMP',0.011)*smp(H,Ph)*ran*(1-ss(-6,3,Ph[...,1]-naht(name,Ph)))*(1-ss(0.93,1.0,v))[:,None]
    else: h=E_('AMPA',0.0145)*smp(H,Ph)*ran*(1-ss(-6,3,Ph[...,1]-naht(name,Ph)))*ss(0.02,0.10,qA)[:,None]
    h=h*ss(0,0.05,D)
    S_=(Ph[...,1]-naht(name,Ph))/K   # Meter unter der Naht: Stoff bauscht sich darüber, Kehle an der Naht, Rippe setzt dünner an
    rel=0.0020*np.exp(-0.5*((S_+0.022)/0.017)**2)-0.0012*np.exp(-0.5*(S_/0.0025)**2)+0.0009*np.exp(-0.5*((S_-0.012)/0.008)**2); lg_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[NS//2 if ru else n//2],axis=0),axis=1))]/K
    h=h*(1-0.55*np.exp(-0.5*((S_+0.012)/0.030)**2)*(1.25 if ru else 0.75))+rel*ran
    X=np.stack([(P[...,0]-X0)/K,sg*(D+h)+yc(P),(Y0-y)/K],-1); out[name]=dict(P=P,Ph=Ph,D=D+h,X=X,S=S_)
FR=lambda P: P[:,::-1]; teil('rumpf_v',bf,bf,GV,HF,-1); teil('rumpf_h',bb,FR(bbf),GH,HB,1)
aL,aR=aermel(F,'L'),aermel(F,'R'); teil('arm_vL',aL,aL,GV,HF,-1); teil('arm_vR',aR,aR,GV,HF,-1); teil('arm_hL',aL,aermel(B,'R'),GH,HB,1); teil('arm_hR',aR,aermel(B,'L'),GH,HB,1)
arows=np.arange(NS-1,NS-1+NA)[::-1]
for sd,cx in (('L',0),('R',-1)):
    for w in 'vh': E=out['rumpf_'+w]['X'][arows,cx]; A_=out['arm_'+w+sd]['X']; d=E-A_[0]; A_+=d[None]*np.exp(-(qA/0.06)**2)[:,None,None]; print(sd,w,'Armloch Abweichung mm',round(float(np.abs(d).max()*1e3),2))
iu=(u>=UN[0]-1e-9)&(u<=UN[1]+1e-9); i0,i1=np.where(iu)[0][[0,-1]]
# ---- Kragen: Bündchen steht auf der Halsnaht, Oberkante aus den Fotos
nf,nb_=120,110; Xv,Xh=out['rumpf_v']['X'],out['rumpf_h']['X']; res=lambda Q,n: (lambda L: np.stack([np.interp(np.linspace(0,L[-1],n),L,Q[:,k]) for k in range(3)],1))(np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))])
for X_ in (Xv,Xh): pass
sv,sh=res(Xv[-1,i0:i1+1],nf),res(Xh[-1,i0:i1+1],nb_)[::-1]; seam=np.vstack([sv,sh[1:-1]]); n=len(seam)
def tk(T,sg,b,m):   # Oberkante: Höhe und Breite aus dem Foto, Tiefe etwas kleiner als an der Naht
    T=np.array(T); xc,xa=0.5*(T[0,0]+T[-1,0]),0.5*(T[-1,0]-T[0,0]); p=C(T)(np.linspace(0,1,m)); return np.c_[(p[:,0]-X0)/K,sg*b*ov(p[:,0],xc,xa+0.5)+0.020,(Y0-p[:,1])/K]
Tv,Th=res(tk(F['topf'],-1,BV*E_('TOPV',0.80),900),nf),res(tk(tb,1,BH*E_('TOPH',0.82),900),nb_)[::-1]; top=np.vstack([Tv,Th[1:-1]])
gw=lambda q,s: np.stack([gaussian_filter1d(q[:,k],s,mode='wrap') for k in range(3)],1); top=gw(top,5); s2=gw(seam,4); ds=s2-seam; seam=s2
for X_,d_ in ((Xv,np.stack([np.interp(np.linspace(0,1,i1-i0+1),np.linspace(0,1,nf),ds[:nf,k]) for k in range(3)],1)),(Xh,np.stack([np.interp(np.linspace(0,1,i1-i0+1),np.linspace(0,1,nb_),np.vstack([ds[nf-1:],ds[:1]])[::-1][:,k]) for k in range(3)],1))):
    fl=np.zeros((NU,3)); fl[i0:i1+1]=d_; fl[:i0]=d_[0]*np.exp(-(np.arange(i0)[::-1]/8.)**2)[:,None]; fl[i1+1:]=d_[-1]*np.exp(-(np.arange(NU-i1-1)/8.)**2)[:,None]; X_+=fl[None]*np.exp(-(np.arange(len(X_))[::-1]/8.)**2)[:,None,None]
sc=np.r_[np.arange(0,i0+1),np.arange(i1,NU)]; m_=0.5*(Xv[-1,sc]+Xh[-1,sc]); Xv[-1,sc]=Xh[-1,sc]=m_
fein=lambda Rr: np.vstack([a_*(1-t)+b_*t for a_,b_ in zip(Rr[:-1],Rr[1:]) for t in np.linspace(0,1,24)[:,None]]); kv,kh=fein(Xv[-1,i0:i1+1]),fein(Xh[-1,i0:i1+1]); r0=seam.copy(); r0[:nf]=kv[KD(kv).query(seam[:nf])[1]]; r0[nf:]=kh[KD(kh).query(seam[nf:])[1]]; print('Halsrand mm',round(float(np.linalg.norm(r0-seam,axis=1).max()*1e3),2)); seam=r0
dirs=top-seam; tang=np.roll(seam,-1,0)-np.roll(seam,1,0); tang/=np.linalg.norm(tang,axis=1,keepdims=True); nor=np.cross(tang,dirs); nor/=np.linalg.norm(nor,axis=1,keepdims=True)+1e-9; cen=seam.mean(0); nor*=np.where(np.median((nor[:,:2]*(seam[:,:2]-cen[:2])).sum(1))<0,-1,1); nor=gw(nor,5); nor/=np.linalg.norm(nor,axis=1,keepdims=True); du=dirs/np.linalg.norm(dirs,axis=1,keepdims=True)
prof=[(-0.02,-0.0012),(0.0,-0.0004),(0.03,0.0010),(0.10,0.0030),(0.25,0.0048),(0.45,0.0054),(0.65,0.0049),(0.82,0.0038),(0.93,0.0022),(0.985,-0.0002),(1.0,-0.0028),(0.985,-0.0052),(0.93,-0.0070),(0.80,-0.0080),(0.5,-0.0088),(0.25,-0.0090),(0.05,-0.0088),(-0.06,-0.0084)]
eck=np.minimum(np.linalg.norm(seam-seam[0],axis=1),np.linalg.norm(seam-seam[nf-1],axis=1)); dk=(1-0.15*np.exp(-(eck/0.045)**2))[:,None]
wul=(0.0034*np.exp(-(eck/0.028)**2))[:,None]; KR=np.array([seam+dirs*a+nor*(b*(dk*0.8 if b>0 else 1)+wul*float(np.exp(-((a-0.02)/0.16)**2))*(j<8)) for j,(a,b) in enumerate(prof)]).transpose(1,0,2)
pf,topf=C(F['neck'])(np.linspace(0,1,nf)),C(F['topf'])(np.linspace(0,1,nf)); tq=np.linspace(0,1,nb_)[1:-1]; pbk,tbk=C(B['neck'])(tq),C(B['topb'])(tq)   # im Rückenbild links->rechts = Körper rechts->links
kph=np.array([[*(pf[i]+(topf[i]-pf[i])*np.clip(a,0,1)),0] if i<nf else [*(pbk[i-nf]+(tbk[i-nf]-pbk[i-nf])*np.clip(a,0,1)),1] for i in range(n) for a,_ in prof]).reshape(n,len(prof),3)
np.savez(os.environ.get('TEE_AUS','form.npz'),kragen=KR,kragen_ph=kph,prof=np.array(prof),nf=nf,u=u,v=v,NS=NS,NA=NA,NU=NU,NQ=NQ,i0=i0,i1=i1,seam=seam,kdir=du,knor=nor,**{k+'_'+q:w[q] for k,w in out.items() for q in ('P','Ph','D','X','S')})
for k,w in out.items(): print(k,w['X'].shape,'x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f'%tuple(f(w['X'][...,i]) for i in range(3) for f in (np.min,np.max)))
if os.environ.get('PRUEF'):
    for sd,cx in (('L',0),('R',-1)):
        P=out['rumpf_v']['P'][arows,cx]; a=np.sqrt(np.maximum(tiefe(GV,P[None],1)[0],0))/K; b=np.sqrt(np.maximum(tiefe(GV,P[None],2 if sd=='L' else 3)[0],0))/K; print(sd,(a*1e3).round(0)[::4],(b*1e3).round(0)[::4])
    A_=out['arm_vR']; print(A_['X'][5:60:5,:6,1].round(4)); print(out['arm_hR']['X'][5:60:5,:6,1].round(4)); print(A_['P'][5:60:5,:3].round(1))
