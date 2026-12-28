# Textur für Sweater mit Bund und Bündchen: jedes Texel kennt seine Fotolage. Stoff aus dem Foto (foto.py), gestreckte Seiten aus dem Stoffbild,
# Rippen, Doppelnähte und Stiche scharf gezeichnet (Lage aus dem Foto), Umgebungsverschattung aus der Form (ao.py).
import numpy as np, cv2, os, json
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt as edt
from scipy.spatial import cKDTree as KD
import netz as N, falten_arm
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); E=lambda k,d: float(os.environ.get(k,d)); W,H=N.ATW,N.ATH; K=870.; rng=np.random.default_rng(4)
bl=lambda A,s: cv2.GaussianBlur(A.astype(np.float32),(0,0),s)
PH={}
for n in ('front','back'): A=np.load('ph_'+n+'.npy'); G=cv2.resize(A,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); PH[n]=G+(G-cv2.GaussianBlur(G,(0,0),1.6))*0.35
hol=lambda n,x,y: np.stack([map_coordinates(PH[n][...,c],[y*2+.5,x*2+.5],order=1,mode='nearest') for c in range(3)],-1)
def raster(uv,vals):
    n,m=uv.shape[:2]; out=np.zeros((H,W,vals.shape[-1]),np.float32); hit=np.zeros((H,W),bool); q=np.c_[uv[...,0].ravel()*W-0.5,uv[...,1].ravel()*H-0.5]; v=vals.reshape(-1,vals.shape[-1]).astype(np.float32)
    i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    for t in T:
        p=q[t]; x0,y0=np.floor(p.min(0)-0.01).astype(int); x1,y1=np.ceil(p.max(0)+0.01).astype(int); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; k=(b>=-0.02)&(c>=-0.02)&(b+c<=1.02)&(X>=0)&(Y>=0)&(X<W)&(Y<H)
        if k.any(): B,C=b[k][:,None],c[k][:,None]; out[Y[k],X[k]]=v[t[0]]*(1-B-C)+v[t[1]]*B+v[t[2]]*C; hit[Y[k],X[k]]=True
    return out,hit
# Ärmelaußenseite: Faltenhelligkeit vorn und hinten je Zeile am Rand der gut sichtbaren Fläche abgelesen und über die Außenseite verbunden
FLG={}
def _rand(t):
    Ph=N.F[t+'_Ph']; X=N.X[t]; n='front' if N.SG[t]<0 else 'back'; G=cv2.GaussianBlur(PH[n].mean(-1).astype(np.float32),(0,0),6); V=map_coordinates(G,[Ph[...,1]*2+.5,Ph[...,0]*2+.5],order=1,mode='nearest'); s=np.c_[np.zeros(len(X)),np.cumsum(np.linalg.norm(np.diff(X,axis=1),axis=2),1)]; sx=np.linalg.norm(np.gradient(X,axis=1),axis=2)/np.maximum(np.linalg.norm(np.gradient(Ph,axis=1),axis=2),1e-3)*K
    m=sx.shape[1]//2; c0=np.array([np.where(q[:m]>1.45)[0].max()+1 if (q[:m]>1.45).any() else 2 for q in sx]); c0=np.clip(gaussian_filter(c0.astype(float),6),3,m).astype(int); r=np.arange(len(X)); return s,s[r,c0],np.stack([V[r,np.clip(c0+k,0,X.shape[1]-1)] for k in (2,5,8,11)]).mean(0)
for a_ in 'LR':
    (sf,af_,vf),(sb,ab_,vb)=_rand('arm_v'+a_),_rand('arm_h'+a_); vf,vb=[gaussian_filter(q,1.2) for q in (vf,vb)]; mf,mb_=[gaussian_filter(q,45) for q in (vf,vb)]
    n_r=len(vf); r_=np.arange(n_r)[:,None].astype(float)
    for t,s_,a0,sg_ in (('arm_v'+a_,sf,af_,0),('arm_h'+a_,sb,ab_,1)):
        q=np.clip(s_/a0[:,None],0,1.0); lf=0.5*(1-q) if sg_==0 else 1-0.5*(1-q); wl=ss(0,1,lf); sch=3.5*np.sin(np.pi*lf)*np.sin(r_/11.+(1.3 if a_=='L' else 0))   # Falten laufen leicht schräg
        g1=map_coordinates(vf-mf,[np.clip(r_+sch,0,n_r-1)],order=1); g2=map_coordinates(vb-mb_,[np.clip(r_+sch,0,n_r-1)],order=1); FLG[t]=(g1*(1-wl)+g2*wl)*(1.5-0.35*np.sin(np.pi*lf))+mf[:,None]*(1-wl)+mb_[:,None]*wl+E('FT',0.32)*falten_arm.hoehe(N.F[t+'_S'],a_,lf)
RP=E('RP',0.0042); FL=np.full((H,W),-9.,np.float32); TEX=np.zeros((H,W,3),np.float32); INS=np.zeros((H,W),np.int8); POS=np.zeros((H,W,3),np.float32); NOR=np.zeros((H,W,3),np.float32); STR=np.ones((H,W),np.float32); SB=np.full((H,W),-9.,np.float32); RC=np.zeros((H,W),np.float32); HM=np.full((H,W),9.,np.float32); PX=np.zeros((H,W),np.float32); PY=np.zeros((H,W),np.float32); RD=np.full((H,W),9.,np.float32)
for k,t in enumerate(N.T):
    Ph=N.F[t+'_Ph']; n='front' if N.SG[t]<0 else 'back'; X=N.X[t]; ru=t.startswith('rumpf'); no=lambda A,ax: np.linalg.norm(np.gradient(A,axis=ax),axis=2)
    st=np.maximum(no(X,1)/np.maximum(no(Ph,1),1e-3),no(X,0)/np.maximum(no(Ph,0),1e-3))*K
    lang=np.c_[np.zeros(len(X)),np.cumsum(np.linalg.norm(np.diff(X,axis=1),axis=2),1)]; hoch=np.r_[np.zeros((1,X.shape[1])),np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=2),0)]; saum=hoch if ru else hoch[-1:]-hoch; r_=6 if ru else len(X)-7; rc=lang[r_]; rc=rc/rc[-1]*np.round(rc[-1]/RP); rd=np.minimum(lang,lang[:,-1:]-lang); rd=np.where((np.arange(len(X))[:,None]>=N.NS),9.,rd) if ru else rd; rd=np.minimum(rd,np.where((N.u<=0.32)|(N.u>=0.68),hoch[-1:]-hoch,9.)) if ru else rd
    o,h=raster(N.UVN[t],np.dstack([Ph,X,N.norm(X,N.SG[t]),st,N.F[t+'_S'],np.broadcast_to(rc[None],lang.shape),saum,rd,FLG.get(t,np.full(lang.shape,-9.))])); q=o[h]; TEX[h]=hol(n,q[:,0],q[:,1]); INS[h]=k+1; PX[h]=q[:,0]; PY[h]=q[:,1]; POS[h]=q[:,2:5]; NOR[h]=q[:,5:8]; STR[h]=q[:,8]; SB[h]=q[:,9]; RC[h]=q[:,10]; HM[h]=q[:,11]; RD[h]=q[:,12]; FL[h]=q[:,13]
# Kapuze: 7 außen, 8 innen. KA Abstand von der Öffnungskante, KB Abstand von der unteren Naht (außen) bzw. Nackennaht (innen), KX seitliche Lage
KA,KB,KX=[np.full((H,W),9.,np.float32) for _ in range(3)]; KS=np.full((H,W),9.,np.float32); KZ,KL=[np.zeros((H,W),np.float32) for _ in range(2)]; _nk=lambda Q: (lambda n: n/(np.linalg.norm(n,axis=2,keepdims=True)+1e-12))(np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0)))
_bo=lambda Q: np.c_[np.zeros(len(Q)),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2),1)]
_HI=N.HI[:,:N.HN+8]; _no=_nk(N.HO); _r=(N.HO-[.0035,.03,0])*[1,1,0]; _no*=np.sign((_no*_r)[:,20].sum()); _ni=_nk(N.HI)[:,:N.HN+8]; _ni*=np.sign((_ni*(N.HO[:,:1]-[.0035,.03,0])*[1,1,0])[:,3].sum())*-1
_fz,_fl=N.HZ['FZ'],N.HZ['FZL']
for k_,Q_,n_,uv_,e_ in ((7,N.HO,_no,N.HUO,N.HNO-1),(8,_HI,_ni,N.HUI,N.HN)):
    b_=_bo(Q_); o,h=raster(uv_,np.dstack([Q_,n_,b_,b_-b_[:,e_:e_+1],Q_[...,0]-.0035,_fz if k_==7 else 0*b_,_fl if k_==7 else 0*b_,N.HZ['ZK'] if k_==7 else 0*b_+9])); q=o[h]; INS[h]=k_; POS[h]=q[:,:3]; NOR[h]=q[:,3:6]; KA[h]=q[:,6]; KB[h]=q[:,7]; KX[h]=q[:,8]; KZ[h]=q[:,9]; KL[h]=q[:,10]; KS[h]=q[:,11]
ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); f=lambda A: A[ix[0],ix[1]]; TEX,ins,PO,NO,STR,SB,RC,HM,RD,KA,KB,KX,PX,PY,FL,KS=[f(A) for A in (TEX,INS,POS,NOR,STR,SB,RC,HM,RD,KA,KB,KX,PX,PY,FL,KS)]; KP=np.zeros((H,W),np.float32); KJ=KP; hau=ins>=7
stoff=ins<7; ru=ins<3; arm=stoff&~ru; med=np.median(TEX[ok&stoff&(STR<1.3)],0); print('Mittelton',np.exp(med).round(1))
# Stoffbild direkt in der (verzerrungsarmen) Abwicklung, je Teil versetzt
Q=np.load('quilt.npy').astype(np.float32); n_=len(Q); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); spg=lambda a: (lambda b: np.where(b>n_-1,2*(n_-1)-b,b))(np.mod(a,2*(n_-1))).astype(np.float32); of=np.array([0,40,410,130,560,300,720,0,350],np.float32)[ins]; probe=cv2.remap(Q,spg(xx/N.PPM*K*1.3+of),spg(yy/N.PPM*K*1.3+of*.7),cv2.INTER_CUBIC); probe=0.85*probe+(probe-cv2.GaussianBlur(probe,(0,0),2.0))*0.15
w=ss(1.30,1.75,STR)*stoff; w=bl(np.maximum(w,bl(w,6)),6); w=np.maximum(w,(1-ss(0.012,0.040,RD))*stoff); w=np.where(stoff,w,1.); ww=((1-w)*ok*stoff+1e-4).astype(np.float32); b=np.stack([bl(TEX[...,c]*ww,46) for c in range(3)],-1)/bl(ww,46)[...,None]; b=np.where(np.isfinite(b),b,med); _kr=(1-ss(0.004,0.075,RD))[...,None]; b=b*(1-_kr)+med*_kr; ziel=b*0.75+med*0.25+probe*0.85
aus_=arm&(FL>-5)&(bl(np.where(FL>-5,1,0),1)>0.9); wa=ss(1.22,1.6,STR)*arm; wa=bl(np.maximum(wa,bl(wa,10)),12); seite=np.zeros((H,W),bool); seite[aus_]=True; ziel=np.where((arm&(FL>-5))[...,None],(med+(FL-med.mean())[...,None]*0.80)+probe*0.85,ziel); w=np.where(arm,np.maximum(w,wa),w)
L=TEX*(1-w[...,None])+ziel*w[...,None]
# Kapuze aus dem Foto: nur was von vorn sichtbar ist, sonst Stoff im Mittelton. Unter der Kapuze liegt am Rumpf ebenfalls nur Stoff.
exec('A=lambda *q: np.array(q,float); F_={}\n'+open('masse.py').read()[open('masse.py').read().index('H={}'):].replace('H=','KM=',1).replace("H['","KM['")); import vis
SCH={}
def _hol(n):
    I_=cv2.imread('roh_%s.png'%n).astype(np.float32)[...,::-1]; _a=(cv2.imread('%s_rgba.png'%n,-1)[...,3]>250).astype(np.uint8); _a=cv2.erode(_a,np.ones((3,3)))>0
    _q=np.vstack([KM['Bl'],KM['Br'][::-1],[[790,146],[790,0],[290,0],[290,146]]]) if n=='front' else np.vstack([KM['HU'],[[790,146],[790,0],[300,0],[300,146]]]); _z=np.zeros(_a.shape,np.uint8); cv2.fillPoly(_z,[np.round(_q).astype(np.int32)],1); _sch=edt(_z==0); _z=cv2.erode(_z,np.ones((13,13) if n=='back' else (7,7)))>0; _vol=_a.copy(); _a=_a&(_z|(_sch>40)); SCH[n]=_sch; _x=edt(~_a,return_distances=False,return_indices=True); I_=I_[_x[0],_x[1]]; IL=np.log(np.maximum(I_,9)); IL=bl(IL,2.4); _y=IL.mean(-1,keepdims=True); IL=_y+bl(IL-_y,5)
    _p=_vol; _p[:330]=0; _p[850:]=0; _p[:,:330]=0; _p[:,770:]=0; _p&=(np.load('printmask_%s.npy'%n)<.02); print(n,'Median Foto',np.exp(np.median(IL[_p],0)).round(1)); return IL-np.median(IL[_p],0)+med
IL,ILB=_hol('front'),_hol('back')
hx,hy=PO[...,0]*K+544,518-PO[...,2]*K; _vs=vis.sicht(PO,hau); _vs=cv2.morphologyEx(_vs,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(25,25)))*hau; hv_=_vs*np.where(ins==7,ss(0.10,0.72,-NO[...,1]),ss(0.03,0.28,-NO[...,1]))*hau; _i=hau*(PO[...,2]*0+1)>0; hw=np.clip(bl(hv_,5)/np.maximum(bl(hau.astype(np.float32),5),1e-2),0,1)*np.minimum(1,bl(hv_,1.2)*1.0)
hvb=vis.sicht(PO,hau,sg=-1)*ss(0.10,0.62,NO[...,1])*(ins==7); hwb=np.clip(bl(hvb,5)/np.maximum(bl(hau.astype(np.float32),5),1e-2),0,1)*np.minimum(1,bl(hvb,1.2))
def _weich(q,lo,hi,s):   # weich begrenzen und auf der Kapuze weichzeichnen: Schatten ohne ausgefranste Kanten
    q=np.where(q<0,lo*np.tanh(q/lo),hi*np.tanh(q/hi))[...,0]; o=np.zeros_like(q)
    for k in (7,8): m=((ins==k)&ok).astype(np.float32); o=np.where(ins==k,bl(q*m,s)/np.maximum(bl(m,s),1e-2),o)
    return o[...,None].astype(np.float32)
HB_=np.stack([map_coordinates(ILB[...,c],[hy,1088-hx],order=1,mode='nearest') for c in range(3)],-1); _lt=(HB_-med).mean(-1,keepdims=True); _lt=_weich(_lt,-.5,.5,3.5)*1.35+.12+2.1*np.clip(-NO[...,2:],0,.8); HB_=med+_lt+(HB_-med-_lt)*0.35
HL=np.stack([map_coordinates(IL[...,c],[hy,hx],order=1,mode='nearest') for c in range(3)],-1); _lt=(HL-med).mean(-1,keepdims=True); _lu=np.where(ins==7,-0.32,-2.2+1.75*(1-ss(0.006,0.013,KA))); _lo_=np.where(ins==7,_weich(_lt,-.32,.10,7)[...,0],np.clip(_weich(_lt,-2.2,.10,4)[...,0],_lu,None)); HL=med+_lo_[...,None]*np.where(ins==7,0.8,1.0)[...,None]+(HL-med-_lt)*0.35
_ti=(ins==8)*ss(-0.050,0.0,KB)   # innen zur Nackennaht hin dunkler
HG=med+(-0.05*(ins==8)-0.55*_ti)[...,None]; HL=HL+(0.17*(ins==8)*(1-ss(-.012,0,KB)))[...,None]; HX=HG*(1-hw[...,None])+HL*hw[...,None]; HX=HX*(1-hwb[...,None])+HB_*hwb[...,None]+probe*0.8; L=np.where(hau[...,None],HX,L); print('Kapuze aus dem Foto',(hw[hau]>.5).mean().round(2))
_bk=np.vstack([[[300,0],[300,128]],KM['Bl'],KM['Br'][::-1],[[790,128],[790,0]]]); _bm=np.zeros((1024,1088),np.uint8); cv2.fillPoly(_bm,[np.round(_bk).astype(np.int32)],1); _bm=bl(_bm,1.5); _un=map_coordinates(_bm,[PY,PX],order=1)*(ins==1); L=L*(1-_un[...,None])+(med+probe*.85)*_un[...,None]
_bk=np.vstack([KM['HU']+[0,2],[[790,0],[300,0]]]); _bm=np.zeros((1024,1088),np.uint8); cv2.fillPoly(_bm,[np.round(_bk).astype(np.int32)],1); _bm=bl(_bm,1.5); _un=map_coordinates(_bm,[PY,PX],order=1)*(ins==2); L=L*(1-_un[...,None])+(med+probe*.85)*_un[...,None]
_lo=bl((L-med).mean(-1)*ok,9)/np.maximum(bl(ok,9),1e-2); L=L-(0.36*np.minimum(_lo+0.04,0)*ss(1.02,1.35,bl(STR,8))*arm)[...,None]   # dunkle Flecken an der Außenseite aufhellen, die Form trägt die Falte
_hs=(1-ss(0.012,0.034,RD))*ru*ss(0.05,0.085,np.abs(PO[...,0])); _lo=bl((L-med).mean(-1)*ok,5)/np.maximum(bl(ok,5),1e-2); L=L-(0.75*np.minimum(_lo+0.02,0)*_hs)[...,None]   # Kragenschatten aus dem Foto seitlich aufhellen
_t=(L-med).mean(-1); _k=np.where(arm,0.08,0.14); _f=np.where(ins>4,0.55,np.where(arm,0.55,0.8)); _t=np.where(ins>4,bl(_t*(ins>4),3)/np.maximum(bl((ins>4)*1.,3),1e-2),_t); _u=np.maximum(_t-_k,0); L=L-(bl(_u,1.5)*(1-_f))[...,None]; _t=(L-med).mean(-1,keepdims=True); L=med+_t+(L-med-_t)*(1-0.6*ss(-0.05,0.15,_t))   # Glanzgrate senken, Lichter neutral
# Flankenfalten der Ärmel: Faltenbild des Fotos läuft nach außen aus -> aus der Form (Höhe) kommt genug Zeichnung
bandm=stoff*ss(0.0005,0.003,SB); rip_=np.cos(RC*2*np.pi); rl=np.sign(rip_)*np.abs(rip_)**0.75
kz=np.zeros((H,W),bool); innen=kz*ss(9.6,10.8,KJ); kv=kz*ss(0.03,0.10,KP)
z=rng.normal(0,1,(H,W)).astype(np.float32); f1=bl(z,0.8); f1/=f1.std(); f2=cv2.GaussianBlur(np.roll(z,99,0),(0,0),sigmaX=2.2,sigmaY=3.4); f2/=f2.std(); f3=bl(np.roll(z,777,1),9); f3/=f3.std(); f4=bl(np.roll(z,333,1),40); f4/=f4.std()
glatt=np.where((bandm>0)[...,None]&stoff[...,None],L*(1-0.55*bandm[...,None])+(b*0.6+med*0.4)*0.55*bandm[...,None],L); L=np.where(kz[...,None],med+0.010+(0.09*ss(-0.02,0.04,PO[...,1]))[...,None]+probe*0.35,glatt)
rm=np.maximum(bandm*(1-0.0),kv); hoehe=np.zeros((H,W),np.float32)
D=rm*(E('RA',0.022)*rl*np.clip(1+0.12*f3+0.10*f4,0.4,1.5)+0.007*f3+0.008*f4+0.045)+0.005*kv*rl; hoehe+=rm*0.15*rl
g=lambda x,m,s: np.exp(-0.5*((x-m)/s)**2)
st=lambda per,lo: lo+(1-lo)*(0.5+0.5*np.sin(RC*0+per))   # Stichmuster
bog=(np.arctan2(PO[...,1],PO[...,0]-np.where(arm,np.sign(PO[...,0])*0.40,0))*0.0)
lauf=RC*RP; sti=0.62+0.38*(np.sin(lauf*2*np.pi/0.0034)>-0.35); ab=0.85+0.22*f4
# Bund- und Bündchennaht: dunkle Linie, helle Doppelkante darüber
s_=SB; sn=E('NB',0.42)*stoff*((-0.40*g(s_,0.0008,0.0012)+0.55*g(s_,-0.0030,0.0018)*(0.6+0.4*sti)*ab-0.10*g(s_,-0.0066,0.0009)+0.08*g(s_,-0.0092,0.0018)*ab-0.10*g(s_,0.0055,0.0035))); D+=sn; hoehe+=0.6*stoff*(-1.1*g(s_,0.0004,0.0013)+0.8*g(s_,-0.0036,0.0016)-0.7*g(s_,-0.0068,0.0011))
# Armlochnaht: Abstand zur Nahtkurve, Doppelkante liegt auf der Rumpfseite
ar=np.arange(N.NS-1,len(N.X['rumpf_v'])); fein=lambda P,m=10: np.vstack([P[:-1]*(1-a)+P[1:]*a for a in np.linspace(0,1,m,endpoint=False)]); da=np.full((H,W),9.,np.float32); la=np.zeros((H,W),np.float32)
for c_ in (0,-1):
    C=np.vstack([fein(N.X['rumpf_v'][ar,c_]),fein(N.X['rumpf_h'][ar,c_][::-1])]); al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; o_=np.lexsort((np.r_[np.arange(len(C)//2),np.arange(len(C)//2)],np.r_[np.zeros(len(C)//2),np.ones(len(C)-len(C)//2)][:len(C)//2*2])) if 0 else None
    m=stoff&(np.sign(PO[...,0])==(-1 if c_==0 else 1))&(SB<-0.3); d,i=KD(C).query(PO[m],distance_upper_bound=0.05,workers=4); i=np.minimum(i,len(C)-1); da[m]=np.minimum(da[m],d); la[m]=C[i][:,2]*1.25
sd=np.where(ru,-1,1)*da; sti2=0.62+0.38*(np.sin(la*2*np.pi/0.0034)>-0.35); _an=ss(0.004,0.020,np.minimum(np.linalg.norm(PO-N.X['rumpf_v'][N.NS-1,0],axis=-1),np.linalg.norm(PO-N.X['rumpf_v'][N.NS-1,-1],axis=-1))); D+=E('NA',0.25)*_an*stoff*(-0.50*g(sd,0.0004,0.0012)+0.24*g(sd,-0.0032,0.0015)*(0.6+0.4*sti2)*ab-0.20*g(sd,-0.0066,0.0009)+0.06*g(sd,-0.0092,0.0018)*ab-0.06*g(sd,0.0045,0.003)); hoehe+=0.0*stoff*(-1.2*g(sd,0.0004,0.0014)+0.8*g(sd,-0.0036,0.0016)-0.7*g(sd,-0.0070,0.0011))
# Kragennaht
se=N.F['seam']; C=fein(np.vstack([se,se[:1]])); dn=np.full((H,W),9.,np.float32); ln=np.zeros((H,W),np.float32); al=np.tile(np.arange(len(se))[None],(10,1)).ravel()+np.repeat(np.linspace(0,1,10,endpoint=False),len(se)); al=al/len(se); m=ru&(PO[...,2]>0.30); d,i=KD(C).query(PO[m],distance_upper_bound=0.05,workers=4); i=np.minimum(i,len(C)-1); dn[m]=d; ln[m]=al[i]
dn[:]=9.; sti3=0.55+0.45*(np.sin(ln*2*np.pi/0.0034)>-0.35); D+=0.6*ru*(-0.20*g(dn,0.0,0.0013)+0.05*g(dn,0.0032,0.0016)*(0.45+0.55*sti3)*ab-0.25*g(dn,0.0066,0.0010)-0.05*g(dn,0.006,0.008)); hoehe+=0.6*ru*(-0.4*g(dn,0.,0.0012)+0.4*g(dn,0.0036,0.0018)-0.4*g(dn,0.0072,0.0011))
D+=kz*(0.07*g(KP,0.02,0.08)+0.10*g(KP,0.985,0.03)*(1-innen))+innen*(0.30-0.26*g(KP,1.0,0.14))
# Angesetzter Ärmel: feine Naht quer über dem Oberarm, vorn gemessen, hinten gespiegelt
def abst(P,off=0.):   # Abstand (m) in Fotopixeln und Lauflänge
    P=fein(np.array(P,float),40); d,i=KD(P).query(np.c_[PX.ravel(),PY.ravel()],distance_upper_bound=40,workers=4); i=np.minimum(i,len(P)-1); T_=np.gradient(P,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True)+1e-9; q=np.c_[PX.ravel(),PY.ravel()]-P[i]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    return np.minimum(d,40).reshape(H,W)/K,(q[:,0]*T_[i,1]-q[:,1]*T_[i,0]).reshape(H,W)/K,l[i].reshape(H,W)/K
sth=lambda l: 0.6+0.4*(np.sin(l*2*np.pi/0.0034)>-0.35)
for q_,hint_ in ():
    q_=q_*[-1,1]+[1088,0] if hint_ else q_; d,_,l=abst(q_); s_=np.where(PY>np.interp(PX,*(q_[np.argsort(q_[:,0])].T)),1,-1)*d; m=(np.isin(ins,(5,6)) if hint_ else np.isin(ins,(3,4)))*(d<0.03)
    D+=E('NS',0.8)*m*(-0.26*g(s_,0,0.0012)+0.12*g(s_,-0.0028,0.0014)*sth(l)-0.10*g(s_,-0.0066,0.0009)*sth(l)-0.05*g(s_,0.004,0.004)); hoehe+=0.6*m*(-1.1*g(s_,0,0.0013)+0.8*g(s_,-0.0034,0.0016)-0.6*g(s_,-0.0066,0.0010))
# Bauchtasche: Kante, Absteppung und der breite Beleg am Eingriff
TP=KM['T']; m=ins==1; _in=map_coordinates(cv2.resize(vis.innen(TP),(1088,1024),interpolation=cv2.INTER_AREA).astype(np.float32),[PY,PX],order=1)>0.5; d,_,l=abst(TP); oben,_,_=abst(TP[:7]); s_=np.where(_in,-d,d); ns=0.7*sth(l)*ab
_ob=(oben<0.022)*(PY<634); D+=m*_ob*(0.20*g(s_,-0.0050,0.0026)-0.26*g(s_,-0.0098,0.0013)); hoehe+=m*_ob*(0.5*g(s_,-0.0050,0.0026)-0.6*g(s_,-0.0098,0.0013))
D+=m*E('TA',0.8)*(1-0.55*ss(790,812,PY))*(-0.27*g(s_,0.0006,0.0013)-0.10*(s_>0)*np.exp(-np.abs(s_)/0.0035)*(d<0.035)+0.24*g(s_,-0.0020,0.0014)-0.20*g(s_,-0.0066,0.0010)*ns+0.06*g(s_,-0.0088,0.0014)-0.18*g(s_,-0.0116,0.0010)*ns*(1-_ob)+0.05*g(s_,-0.0136,0.0014)*(1-_ob)); hoehe+=m*0.7*(-1.0*g(s_,0.0006,0.0014)+0.8*g(s_,-0.0030,0.0020)-0.7*g(s_,-0.0072,0.0011))
for P_ in (KM['ER'],KM['EL']):   # Beleg 28 Pixel neben dem Eingriff
    d,_,l=abst(P_); D+=m*_in*E('TA',0.8)*(-0.22*g(d,0.0315,0.0011)*sth(l)*ab+0.14*g(d,0.0335,0.0016)-0.05*g(d,0.0285,0.0016)); hoehe+=m*_in*0.5*(-0.8*g(d,0.0315,0.0013)+0.4*g(d,0.0345,0.002))
# Kapuze: zwei Teilungsnähte hinten (auch innen sichtbar), Ansatznaht unten, Nackenband innen
hk=ss(-0.01,0.03,PO[...,1]); s_=KX-0.005+0.0010*bl(KZ,4)
D+=(ins==7)*hk*(-0.17*g(s_,0,0.0012)+0.10*g(s_,-0.0030,0.0015)+0.10*g(s_,0.0030,0.0015)-0.10*g(s_,0.0066,0.0009)*ab)+(ins==8)*hk*(KB<0)*(-0.16*g(s_,0,0.0014)+0.05*g(s_,0.004,0.003)); hoehe+=hau*hk*(-1.0*g(s_,0,0.0014)+0.6*g(np.abs(s_),0.0034,0.0017)-0.5*g(s_,0.0068,0.0011))
for P_ in KM.get('FAL',[]):   # übereinanderliegende Lagen am V: Falte aus dem Foto
    P_=fein(np.array(P_,float),30); d,i=KD(P_).query(np.c_[hx[ins==7],hy[ins==7]],distance_upper_bound=12); i=np.minimum(i,len(P_)-1); e_=np.zeros((H,W),np.float32); z_=np.full((H,W),9.,np.float32); z_[ins==7]=np.minimum(d,12)*np.sign(hy[ins==7]-P_[i][:,1])/K; e_[ins==7]=np.sin(np.pi*np.clip((i+30)/(len(P_)+30),0,1))**.5*(PO[ins==7][:,1]<0)
    D+=e_*(-0.42*g(z_,0.0004,0.0014)-0.20*(z_>0)*np.exp(-np.maximum(z_,0)/0.004)*(z_<.012)+0.06*g(z_,-0.003,0.002)); hoehe+=e_*(-1.4*g(z_,0.0004,0.0016)+0.7*g(z_,-0.0035,0.002))
D+=(ins==7)*ss(.03,.09,PO[...,1])*E('SA',0.5)*(-0.26*g(KS,0.031,0.0014)+0.09*g(KS,0.0275,0.0016)-0.08*g(KS,0.0245,0.0008)*ab-.07*g(KS,.038,.005)); hoehe+=(ins==7)*ss(.03,.09,PO[...,1])*(-.9*g(KS,0.031,0.0013)+.5*g(KS,.0275,.002))
D+=(ins==7)*(-0.10*g(KB,-0.0005,0.0016)+0.05*g(KA,0.0010,0.0015))
_tb=(ins==8)*ss(-0.0010,0.0006,KB)*(1-ss(0.0050,0.0062,KB)); _tu=(ins==8)*ss(0.0050,0.0070,KB); L=L*(1-_tb[...,None])+(med+np.array([-0.22,-0.22,-0.22]))*_tb[...,None]-(0.55*_tb*ss(0.030,0.066,np.abs(KX)))[...,None]; L=L*(1-_tu[...,None])+(med+np.array([-1.65,-1.65,-1.65]))*_tu[...,None]; D*=1-0.8*np.maximum(_tb,_tu)
# Schulter- und Seitennaht sehr zart, Kanten von Bund und Bündchen fangen Licht
D+=0+stoff*(0.08*g(HM,0.0,0.0022)-0.06*g(HM,0.0048,0.0020))
dl=dn; L=L*(1-(ss(0.016,0.008,0) if 0 else 0)); L=L+D[...,None]
# Umgebungsverschattung aus der Form
if os.path.exists('ao.png'):
    ao=np.array(Image.open('ao.png').convert('L')).astype(np.float32)[::-1]/255; ao=cv2.resize(ao,(W,H),interpolation=cv2.INTER_CUBIC); _ix=edt(~(cv2.erode(ok.astype(np.uint8),np.ones((5,5)))>0),return_distances=False,return_indices=True); ao=ao[_ix[0],_ix[1]]; ao=np.clip(bl(ao,3),0.02,1); r=np.median(ao[ok]); _la=np.clip(np.log(ao/r),-1.3,0.10); _hs=(1-ss(0.012,0.030,RD))*ru*ss(0.05,0.085,np.abs(PO[...,0])); print('Mulde',(_la*_hs).min().round(2)); _la=_la*(1-_hs)+np.maximum(_la,-0.12)*_hs; _ap=N.X['rumpf_v'][N.NS-1,-1]; _ax=np.exp(-(np.hypot(np.abs(PO[...,0])-abs(_ap[0])-0.012,PO[...,2]-_ap[2]+0.010)/0.045)**2)*stoff; L=L+(E('AXA',0.10)*_ax**2*arm+0.12*_ax**3*ru)[...,None]; _lx=bl((L-med).mean(-1)*ok,5)/np.maximum(bl(ok,5),1e-2); L=L-(0.55*np.minimum(_lx+0.12,0)*_ax)[...,None]; _la=np.where(arm,np.maximum(_la,-0.75),_la); _la=_la*(1-_ax)+np.maximum(_la,-0.22)*_ax; _nn=np.maximum(np.exp(-0.5*(SB/0.009)**2)*stoff,np.maximum(1.8*np.exp(-0.5*(dn/0.012)**2)*ru,1.8*kz*np.exp(-0.5*(KP/0.30)**2))); _la=np.where(hau,np.maximum(_la*np.where(ins==8,1.7,1.),-1.7)*(1-0.85*np.maximum(hw,hwb)),_la); L=L+(E('AOK',0.5)*_la*(1-0.5*_nn))[...,None]; print('AO Median',r.round(2))
for n_,i_,a_,b_ in (('front',1,.75,20.),('back',2,.62,11.)):   # Schlagschatten unter der Kapuzenkante, Breite und Tiefe aus dem Foto
    d_=map_coordinates(SCH[n_].astype(np.float32),[PY,PX],order=1); w_=1-ss(.015,.055,np.abs(PO[...,1]-.019)); a_,b_=a_*(1-w_)+.36*w_,b_*(1-w_)+16*w_; L=L-(a_*np.exp(-(d_/b_)**2)*(ins==i_)*(PY<360))[...,None]
L=L-(0.08*bandm*ru+0.02*bandm*arm)[...,None]
L=L-(0.085*ss(0.28,0.42,PO[...,2])*stoff)[...,None]; _me=cv2.GaussianBlur(np.roll(z,55,1),(0,0),sigmaX=3.2,sigmaY=0.9); _me/=_me.std(); L=L+(0.016*f1+0.016*_me+0.006*f3)[...,None]
L=L[ix[0],ix[1]]   # Rand der Karte mit Stofffarbe füllen, sonst mischen kleine Mip-Stufen Dunkles in die Nahtkanten
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
C=np.exp(L); gr=C.mean(-1,keepdims=True); C=gr+(C-gr)*E('TEE_SAT',1.0); C=srgb(np.clip(lin(np.clip(C,0,255))*E('TEE_HELL',1.24),0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('tex.png')
lm=L.mean(-1).astype(np.float32); hh=np.clip(lm-D-bl(lm-D,5),-0.25,0.25)*1.1+0.16*hoehe+4.2*bl(KL,4)*(ins==7); hh=hh.astype(np.float32); gx=cv2.Sobel(hh,cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh,cv2.CV_32F,0,1)/8; k=E('TEE_NRM',2.0); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); n=n[ix[0],ix[1]]; Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)[::-1]).save('normal.png')
i=np.exp(med)[None,None]*E('INN',0.85)*np.exp(0.05*f1[:1024,:1024,None]+0.03*f2[:1024,:1024,None]); Image.fromarray(np.clip(i,0,255).astype(np.uint8)).save('innen.png')
v_=np.linspace(1,0,1024)[:,None]; fA=0.12+0.88*ss(0.30,0.97,v_); Image.fromarray(np.clip(i*fA[...,None],0,255).astype(np.uint8)).save('innen_arm.png')
J=json.load(open('decal.json')); Z={}
for s,n in (('v','front'),('h','back')):
    if n not in J: continue
    b=J[n]; P=N.F['rumpf_'+s+'_Ph'].copy(); X_=N.X['rumpf_'+s]; k_=(P[...,0]>b['x0'])&(P[...,0]<b['x1'])&(P[...,1]>b['y0'])&(P[...,1]<b['y1']); g_=(1 if s=='v' else -1)*K*E('DK',1.02); xm,zm=X_[...,0][k_],X_[...,2][k_]   # Druck gerade von vorn aufgelegt, in der Größe des Fotos
    P[...,0]=g_*(X_[...,0]-xm.mean())+P[...,0][k_].mean(); P[...,1]=-K*E('DK',1.02)*(X_[...,2]-zm.mean())+P[...,1][k_].mean()+(1.6 if s=='v' else 14.); print('Druck',n,'Mitte Foto',P[k_].mean(0).round(1)); 
    if s=='h':   # Schlagschatten der Kapuze auch auf dem Druck: jedes Pixel des Motivs kennt seinen Abstand zur Kapuzenkante
        if not os.path.exists('decal_back0.png'): Image.open('decal_back.png').save('decal_back0.png')
        De=np.array(Image.open('decal_back0.png').convert('RGBA')).astype(np.float32); hh_,ww_=De.shape[:2]; _px=b['x0']+(np.arange(ww_)+.5)/ww_*(b['x1']-b['x0']); _py=b['y0']+(np.arange(hh_)+.5)/hh_*(b['y1']-b['y0'])
        _c0=(P-0)[k_]; _ax=np.polyfit(_c0[:,0],xm,1); _az=np.polyfit(_c0[:,1],zm,1); _mx=1088-(np.polyval(_ax,_px)*K+544); _my=518-np.polyval(_az,_py)*K; _yy,_xx=np.meshgrid(_my,_mx,indexing='ij'); _d=map_coordinates(SCH['back'].astype(np.float32),[_yy+5*np.exp(-((_xx-544)/85.)**2),_xx],order=1); _am=.30+.70*np.exp(-((_xx-541)/42.)**2)
        De[...,:3]=srgb(lin(De[...,:3])*np.exp(-1.15*_am*np.exp(-(_d/11.)**2))[...,None]); De[...,3]*=(1-.25*_am*np.exp(-(_d/9.)**2)); Image.fromarray(np.clip(De,0,255).astype(np.uint8)).save('decal_back.png'); print('Schatten auf dem Druck, Abstand min',_d.min().round(1),'Zeile0',_d[0,::max(ww_//6,1)].round(0))
    U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-.01)&(U<1.01)&(V>-.01)&(V<1.01); i,j=np.where(m); Z['uv_'+s]=np.dstack([U,V]); Z['box_'+s]=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])])
np.savez('druck.npz',**Z)
