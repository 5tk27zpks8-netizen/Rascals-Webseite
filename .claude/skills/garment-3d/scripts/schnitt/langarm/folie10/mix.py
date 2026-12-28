# erzeugt form.py aus ../sh8/form.py: gleicher Körper, dazu Stehkragen (offen), V-Schlitz, Reißverschlussbahnen
s=open('../sh8/form.py').read()
def r(a,b,n=1):
    global s; assert s.count(a)>=1,a[:80]; s=s.replace(a,b) if n==0 else s.replace(a,b,n)
r("_p[:,0]+=_v*2.5*ss(345,420,_p[:,1])*(1-ss(740,790,_p[:,1]))","_p[:,0]+=_v*2.5*ss(345,420,_p[:,1])*(1-ss(560,592,_p[:,1]))")
r("def schmal(P,q=5.0):","def schmal(P,q=0.0):")
r("F['hemP']=F['hemP']-np.c_","_h0=F['hemP']-np.c_")
r("dicht(NS,0.127,4.0,0.032); qA=dicht(NQ,0.899,4.0,0.036)","dicht(NS,0.112,4.0,0.032); qA=dicht(NQ,0.911,4.0,0.036)")
r("e=(841. if b=='front' else 836.) if k=='r' else (857. if b=='front' else np.interp(np.abs(x-544.),[270,365],[852.,854.5]))","e=881. if k=='r' else np.interp(np.abs(x-544.),[255,362],[913.,925.] if b=='front' else [901.,915.])")
r("aL,aR=aermel(F,'L'),aermel(F,'R'); ","aL,aR=aermel(F,'L'),aermel(F,'R'); Fh=dict(F,cufL=F['cufhL'],cufR=F['cufhR']); aLh,aRh=aermel(Fh,'L'),aermel(Fh,'R'); ")
r("teil('arm_hL',aL,","teil('arm_hL',aLh,"); r("teil('arm_hR',aR,","teil('arm_hR',aRh,")
r("ss(290,420,np.abs(P[...,0]-X0))*ss(420,900,P[...,1])","ss(270,420,np.abs(P[...,0]-X0))*ss(420,960,P[...,1])")
r("a_[:,c_]-b_[:,c_],axis=1).max()<0.004","a_[:,c_]-b_[:,c_],axis=1).max()<0.006")
# Lage der Faltenkurven am Ärmel bleibt relativ zur Bündchennaht
a=s.index("prof=[(-0.06,-0.0024)"); b=s.index("np.savez(os.environ.get('TEE_AUS'")
neu='''# ---- Stehkragen: offener Streifen von der linken Reißverschlusskante um den Nacken zur rechten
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
'''
s=s[:a]+neu+s[b:]
r("kragen=KR,kragen_ph=kph,","kragen=KR,kragen_ph=kph,oben=OBEN,ku=KU,ko=KO,zl=ZL,zr=ZR,zm=ZM,nzl=NLz,nzr=NRz,nzm=NM,zmy=_y,")
r("for sd,cx in (('L',0),('R',-1)):",'''for sd in 'LR':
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
for sd,cx in (('L',0),('R',-1)):'''+"")
open('form.py','w').write(s)
