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
# Kragen
kr=N.KR; nk,mk=kr.shape[:2]; kr2=kr; prof=N.F['prof'][:,0]; _d=np.gradient(kr,axis=0); kn=np.cross(_d,np.gradient(kr,axis=1)); kn/=np.linalg.norm(kn,axis=2,keepdims=True)+1e-9; OB=int(N.F['oben']); cr=N._l/N._l[-1]*np.round(N._l[-1]/E('RPK',0.0041)); 
o,h=raster(N.KUV,np.dstack([kr2,kn,np.broadcast_to(cr[:,None,None],(nk,mk,1)),np.broadcast_to(prof[None,:,None],(nk,mk,1)),np.broadcast_to(np.arange(mk)[None,:,None],(nk,mk,1))])); q=o[h]; INS[h]=7; POS[h]=q[:,:3]; NOR[h]=q[:,3:6]; RC[h]=q[:,6]; KP=np.zeros((H,W),np.float32); KP[h]=q[:,7]; KJ=np.zeros((H,W),np.float32); KJ[h]=q[:,8]
ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); f=lambda A: A[ix[0],ix[1]]; TEX,ins,PO,NO,STR,SB,RC,HM,RD,KP,KJ,PX,PY,FL=[f(A) for A in (TEX,INS,POS,NOR,STR,SB,RC,HM,RD,KP,KJ,PX,PY,FL)]
stoff=ins<7; ru=ins<3; arm=stoff&~ru; med=np.median(TEX[ok&stoff&(STR<1.3)],0); print('Mittelton',np.exp(med).round(1))
# Stoffbild direkt in der (verzerrungsarmen) Abwicklung, je Teil versetzt
Q=np.load('quilt.npy').astype(np.float32); n_=len(Q); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); spg=lambda a: (lambda b: np.where(b>n_-1,2*(n_-1)-b,b))(np.mod(a,2*(n_-1))).astype(np.float32); of=np.array([0,40,410,130,560,300,720,0],np.float32)[ins]; probe=cv2.remap(Q,spg(xx/N.PPM*K*1.3+of),spg(yy/N.PPM*K*1.3+of*.7),cv2.INTER_CUBIC); probe=0.85*probe+(probe-cv2.GaussianBlur(probe,(0,0),2.0))*0.15
w=ss(1.30,1.75,STR)*stoff; w=bl(np.maximum(w,bl(w,6)),6); w=np.maximum(w,(1-ss(0.012,0.040,RD))*stoff); w=np.where(stoff,w,1.); ww=((1-w)*ok*stoff+1e-4).astype(np.float32); b=np.stack([bl(TEX[...,c]*ww,46) for c in range(3)],-1)/bl(ww,46)[...,None]; b=np.where(np.isfinite(b),b,med); _kr=(1-ss(0.004,0.075,RD))[...,None]; b=b*(1-_kr)+med*_kr; ziel=b*0.75+med*0.25+probe*0.85
aus_=arm&(FL>-5)&(bl(np.where(FL>-5,1,0),1)>0.9); wa=ss(1.22,1.6,STR)*arm; wa=bl(np.maximum(wa,bl(wa,10)),12); seite=np.zeros((H,W),bool); seite[aus_]=True; ziel=np.where((arm&(FL>-5))[...,None],(med+(FL-med.mean())[...,None]*0.80)+probe*0.85,ziel); w=np.where(arm,np.maximum(w,wa),w)
L=TEX*(1-w[...,None])+ziel*w[...,None]
_lo=bl((L-med).mean(-1)*ok,9)/np.maximum(bl(ok,9),1e-2); L=L-(0.36*np.minimum(_lo+0.04,0)*ss(1.02,1.35,bl(STR,8))*arm)[...,None]   # dunkle Flecken an der Außenseite aufhellen, die Form trägt die Falte
_d=(L-med).mean(-1).astype(np.float32); _m=(arm&(ins>4)).astype(np.float32); an=lambda sx,sy: cv2.GaussianBlur(_d*_m,(0,0),sigmaX=sx,sigmaY=sy)/np.maximum(cv2.GaussianBlur(_m,(0,0),sigmaX=sx,sigmaY=sy),.02)
_st=np.clip(an(3.,70.)-an(60.,70.),0,1); print('Randlicht Ärmel',_st[_m>0].max().round(3)); L=L-(_st*_m*.95)[...,None]
_zs=ss(.30,.37,PO[...,2])*np.where(ins==2,1.,ss(.075,.115,np.abs(PO[...,0])))*ru; _zs=bl(_zs.astype(np.float32),6); _lo=bl((L-med).mean(-1)*ok*ru,16)/np.maximum(bl((ok&ru).astype(np.float32),16),1e-2); L=L-(.85*(_lo-.46)*_zs)[...,None]; L=L+((.13*ss(.10,.30,PO[...,2])*ru+.20*ss(.24,.40,PO[...,2])*arm))[...,None]
_hs=(1-ss(0.012,0.034,RD))*ru*ss(0.05,0.085,np.abs(PO[...,0])); _lo=bl((L-med).mean(-1)*ok,5)/np.maximum(bl(ok,5),1e-2); L=L-(0.75*np.minimum(_lo+0.02,0)*_hs)[...,None]   # Kragenschatten aus dem Foto seitlich aufhellen
_t=(L-med).mean(-1); _k=np.where(arm,0.05,0.09); _f=np.where(arm,0.8,0.8); _u=np.maximum(_t-_k,0); L=L-(bl(_u,1.5)*(1-_f))[...,None]; _t=(L-med).mean(-1,keepdims=True); L=med+_t+(L-med-_t)*(1-0.6*ss(-0.05,0.15,_t))   # Glanzgrate senken, Lichter neutral
# Flankenfalten der Ärmel: Faltenbild des Fotos läuft nach außen aus -> aus der Form (Höhe) kommt genug Zeichnung
bandm=stoff*ss(0.0005,0.003,SB); rip_=np.cos(RC*2*np.pi); rl=np.sign(rip_)*np.abs(rip_)**0.75
kz=(ins==7); innen=kz*ss(OB-.2,OB+1.2,KJ); kv=0*KP
z=rng.normal(0,1,(H,W)).astype(np.float32); f1=bl(z,0.8); f1/=f1.std(); f2=cv2.GaussianBlur(np.roll(z,99,0),(0,0),sigmaX=2.2,sigmaY=3.4); f2/=f2.std(); f3=bl(np.roll(z,777,1),9); f3/=f3.std(); f4=bl(np.roll(z,333,1),40); f4/=f4.std()
glatt=np.where((bandm>0)[...,None],L*(1-0.55*bandm[...,None])+(b*0.6+med*0.4)*0.55*bandm[...,None],L); L=np.where(kz[...,None],med+0.20*(1-innen)[...,None]+0.02+probe*0.9,glatt)
rm=np.maximum(bandm*(1-0.0),kv); hoehe=np.zeros((H,W),np.float32)
D=rm*(E('RA',0.085)*rl*np.clip(1+0.12*f3+0.10*f4,0.4,1.5)+0.007*f3+0.008*f4-0.10)+0.02*kv*rl; hoehe+=rm*0.55*rl
g=lambda x,m,s: np.exp(-0.5*((x-m)/s)**2)
st=lambda per,lo: lo+(1-lo)*(0.5+0.5*np.sin(RC*0+per))   # Stichmuster
bog=(np.arctan2(PO[...,1],PO[...,0]-np.where(arm,np.sign(PO[...,0])*0.40,0))*0.0)
lauf=RC*RP; sti=0.62+0.38*(np.sin(lauf*2*np.pi/0.0034)>-0.35); ab=0.85+0.22*f4
# Bund- und Bündchennaht: dunkle Linie, helle Doppelkante darüber
s_=SB; sn=stoff*((-0.42*g(s_,0.0008,0.0013)+0.20*g(s_,-0.0030,0.0018)*sti*ab-0.26*g(s_,-0.0066,0.0009)+0.08*g(s_,-0.0092,0.0018)*ab-0.10*g(s_,0.0055,0.0035))); D+=sn; hoehe+=stoff*(-1.1*g(s_,0.0004,0.0013)+0.8*g(s_,-0.0036,0.0016)-0.7*g(s_,-0.0068,0.0011))
# Armlochnaht: Abstand zur Nahtkurve, Doppelkante liegt auf der Rumpfseite
ar=np.arange(N.NS-1,len(N.X['rumpf_v'])); fein=lambda P,m=10: np.vstack([P[:-1]*(1-a)+P[1:]*a for a in np.linspace(0,1,m,endpoint=False)]); da=np.full((H,W),9.,np.float32); la=np.zeros((H,W),np.float32)
for c_ in (0,-1):
    C=np.vstack([fein(N.X['rumpf_v'][ar,c_]),fein(N.X['rumpf_h'][ar,c_][::-1])]); al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; o_=np.lexsort((np.r_[np.arange(len(C)//2),np.arange(len(C)//2)],np.r_[np.zeros(len(C)//2),np.ones(len(C)-len(C)//2)][:len(C)//2*2])) if 0 else None
    m=stoff&(np.sign(PO[...,0])==(-1 if c_==0 else 1))&(SB<-0.3); d,i=KD(C).query(PO[m],distance_upper_bound=0.05,workers=4); i=np.minimum(i,len(C)-1); da[m]=np.minimum(da[m],d); la[m]=C[i][:,2]*1.25
sd=np.where(ru,-1,1)*da; sti2=0.62+0.38*(np.sin(la*2*np.pi/0.0034)>-0.35); _an=ss(0.004,0.020,np.minimum(np.linalg.norm(PO-N.X['rumpf_v'][N.NS-1,0],axis=-1),np.linalg.norm(PO-N.X['rumpf_v'][N.NS-1,-1],axis=-1))); D+=_an*stoff*(-0.50*g(sd,0.0004,0.0012)+0.14*g(sd,-0.0032,0.0015)*sti2*ab-0.30*g(sd,-0.0066,0.0009)+0.06*g(sd,-0.0092,0.0018)*ab-0.06*g(sd,0.0045,0.003)); hoehe+=stoff*(-1.2*g(sd,0.0004,0.0014)+0.8*g(sd,-0.0036,0.0016)-0.7*g(sd,-0.0070,0.0011))
# Kragennaht
se=N.F['seam']; C=fein(np.vstack([se,se[:1]])); dn=np.full((H,W),9.,np.float32); ln=np.zeros((H,W),np.float32); al=np.tile(np.arange(len(se))[None],(10,1)).ravel()+np.repeat(np.linspace(0,1,10,endpoint=False),len(se)); al=al*N._l[-1]/len(se); m=ru&(PO[...,2]>0.30); d,i=KD(C).query(PO[m],distance_upper_bound=0.05,workers=4); i=np.minimum(i,len(C)-1); dn[m]=d; ln[m]=al[i]
sti3=0.55+0.45*(np.sin(ln*2*np.pi/0.0034)>-0.35); D+=ru*(-0.20*g(dn,0.0,0.0013)+0.05*g(dn,0.0032,0.0016)*(0.45+0.55*sti3)*ab-0.25*g(dn,0.0066,0.0010)-0.05*g(dn,0.006,0.008)); hoehe+=ru*(-0.4*g(dn,0.,0.0012)+0.4*g(dn,0.0036,0.0018)-0.4*g(dn,0.0072,0.0011))
_kx=PO[...,0]*K+544; _ky=518-PO[...,2]*K
for n_,sg_,dy_ in (('front',-1,0.),('back',1,0.)):
    G_=PH[n_].mean(-1).astype(np.float32); hp=cv2.GaussianBlur(G_,(0,0),5)-cv2.GaussianBlur(G_,(0,0),70); fx=544+(_kx-544)*(.93 if sg_<0 else -.84); v_=map_coordinates(hp,[np.clip((_ky+dy_)*2+.5,0,G_.shape[0]-1),np.clip(fx*2+.5,0,G_.shape[1]-1)],order=1); w_=kz*(1-innen)*ss(.25,.85,sg_*NO[...,1])*ss(.10,.22,KP)*(1-ss(.80,.92,KP)); w_=w_*(ss(.030,.055,np.abs(PO[...,0]-0.0)) if sg_<0 else 1); L=L+(np.tanh(v_/.16)*.13*w_)[...,None]
KH=KP*0.094   # Meter über der Kragennaht
KA=np.zeros((H,W),np.float32); _e=q_ab=np.minimum(N._l,N._l[-1]-N._l); o,h=raster(N.KUV,np.broadcast_to(np.stack([_e,N._l],-1)[:,None],(nk,mk,2))); RA_=np.full((H,W),9.,np.float32); LA_=np.zeros((H,W),np.float32); RA_[h]=o[h][:,0]; LA_[h]=o[h][:,1]; RA_=RA_[ix[0],ix[1]]; LA_=LA_[ix[0],ix[1]]; aussen=kz*(1-innen)
sti4=0.55+0.45*(np.sin(LA_*2*np.pi/0.0034)>-0.35); sti5=0.55+0.45*(np.sin(KH*2*np.pi/0.0034)>-0.35)
D+=aussen*(-0.22*g(KH,0.0015,0.0022)-0.24*g(KH,0.0118,0.0010)+0.05*g(KH,0.0092,0.0018)*ab-0.34*g(KH,0.0845,0.0011)*(.4+.6*sti4)+0.10*g(KH,0.0885,0.0020)+0.04*g(KP,1.0,0.02)); hoehe+=aussen*(-0.8*g(KH,0.0118,0.0012)-1.0*g(KH,0.0845,0.0013)+0.5*g(KH,0.0890,0.0022))
D+=aussen*(-0.24*g(RA_,0.0125,0.0010)*sti5-0.10*g(RA_,0.0075,0.003)); hoehe+=aussen*(-0.8*g(RA_,0.0125,0.0012))
D+=innen*(-0.10-0.24*g(KH,0.0030,0.0014)-0.16*(1-ss(0.0,0.05,KH)))
_M={'F':{},'B':{}}; exec(open('masse.py').read(),{'np':np,'F':_M['F'],'B':_M['B']})
from scipy.interpolate import PchipInterpolator as _PC
X0,Y0=544.,518.; vorn=ru&(ins==1); hint=ru&(ins==2)
for m_,P_,ob_ in ((vorn&(PX<543),_M['F']['pasL'],1),(vorn&(PX>=543),_M['F']['pasR'],1),(hint,_M['B']['pas'],1)):
    f_=_PC(P_[:,0],P_[:,1],extrapolate=True); xs=np.linspace(P_[0,0]-10,P_[-1,0]+10,900); ys=f_(np.clip(xs,P_[0,0],P_[-1,0])); ys=ys+np.where(xs<P_[0,0],(xs-P_[0,0])*(P_[1,1]-P_[0,1])/(P_[1,0]-P_[0,0]),0)+np.where(xs>P_[-1,0],(xs-P_[-1,0])*(P_[-1,1]-P_[-2,1])/(P_[-1,0]-P_[-2,0]),0); T_=KD(np.c_[xs,ys]); sx_=1 if m_ is not hint else -1; qx=sx_*PO[...,0][m_]*K+X0; qy=Y0-PO[...,2][m_]*K; nb=np.where((np.abs(PY[m_]-np.interp(PX[m_],xs,ys))<16)&(np.abs(PO[...,0][m_])>(0 if m_ is hint else .135)))[0]; nb=nb[::max(1,len(nb)//6000)]; ko_=np.polyfit(qx[nb]-X0,(PY[m_]-qy)[nb],2 if m_ is hint else 1); print('Passe Versatz',ko_.round(4)); qy=qy+np.polyval(ko_,qx-X0)-(24. if m_ is hint else 0.); d_,i_=T_.query(np.c_[qx,qy],distance_upper_bound=20,workers=4); i_=np.minimum(i_,len(xs)-1); sg=np.sign(qy-ys[i_]); sd_=np.where(np.isfinite(d_),d_*sg,99)/K; sl=np.r_[0,np.cumsum(np.hypot(np.diff(xs),np.diff(ys)))][i_]/K; st_=0.55+0.45*(np.sin(sl*2*np.pi/0.0034)>-0.35)
    D[m_]+=-0.42*g(sd_,0.0,0.0011)+0.10*g(sd_,-0.0030,0.0016)*st_-0.20*g(sd_,-0.0064,0.0009)*st_+0.05*g(sd_,0.0030,0.0018); hoehe[m_]+=-1.0*g(sd_,0.,0.0012)+0.6*g(sd_,-0.0032,0.0018)-0.5*g(sd_,-0.0066,0.0010)
# Leiste am Reißverschluss: umlaufende Steppnaht, dunkle Kante am Band, Riegel unten
bx=np.abs(PX-543.2); zl=np.interp(PY,_M['F']['zipL'][:,1],_M['F']['zipL'][:,0]); zr=np.interp(PY,_M['F']['zipR'][:,1],_M['F']['zipR'][:,0]); _off=PY<222; ab_z=np.where(_off,np.where(PX<543.2,zl-PX,PX-zr),bx)/K; ste=np.where(_off,0.0105+0.0085*ss(170,222,PY),0.0190)
_o=1-ss(371.5,374.5,PY); sti6=0.55+0.45*(np.sin(PY/K*2*np.pi/0.0034)>-0.35); sti7=0.55+0.45*(np.sin(PX/K*2*np.pi/0.0034)>-0.35)
D+=vorn*_o*(-0.40*g(ab_z,ste,0.0010)*(0.5+0.5*sti6)+0.11*g(ab_z,ste-0.0040,0.0026)); hoehe+=vorn*_o*(-0.9*g(ab_z,ste,0.0012)+0.4*g(ab_z,ste-0.003,0.002))
_h=1-ss(0.0185,0.0205,ab_z); y1,y2=(PY-365.)/K,(PY-374.)/K; D+=vorn*_h*(-0.42*g(y1,0,0.0010)-0.44*g(y2,0,0.0011)+0.07*g(y1,0.0045,0.0025)); hoehe+=vorn*_h*(-0.9*g(y1,0,0.0012)-0.9*g(y2,0,0.0012))
D+=vorn*(PY<366)*(-0.30*g(ab_z,np.where(_off,0.0066,0.0094),0.0022)); D+=vorn*_h*(PY<372)*(-0.55*g(PY,364.,1.6)*(ab_z<0.0098))
# Schulter- und Seitennaht sehr zart, Kanten von Bund und Bündchen fangen Licht
D+=0+stoff*(0.08*g(HM,0.0,0.0022)-0.06*g(HM,0.0048,0.0020))
dl=dn; L=L*(1-(ss(0.016,0.008,0) if 0 else 0)); L=L+D[...,None]
# Umgebungsverschattung aus der Form
if os.path.exists('ao.png'):
    ao=np.array(Image.open('ao.png').convert('L')).astype(np.float32)[::-1]/255; ao=cv2.resize(ao,(W,H),interpolation=cv2.INTER_CUBIC); _ix=edt(~(cv2.erode(ok.astype(np.uint8),np.ones((5,5)))>0),return_distances=False,return_indices=True); ao=ao[_ix[0],_ix[1]]; ao=np.clip(bl(ao,3),0.02,1); r=np.median(ao[ok]); _la=np.clip(np.log(ao/r),-1.3,0.10); _hs=(1-ss(0.012,0.030,RD))*ru*ss(0.05,0.085,np.abs(PO[...,0])); print('Mulde',(_la*_hs).min().round(2)); _la=_la*(1-_hs)+np.maximum(_la,-0.12)*_hs; _ap=N.X['rumpf_v'][N.NS-1,-1]; _ax=np.exp(-(np.hypot(np.abs(PO[...,0])-abs(_ap[0])-0.012,PO[...,2]-_ap[2]+0.010)/0.045)**2)*stoff; L=L+(0.16*_ax**2*arm)[...,None]; _lx=bl((L-med).mean(-1)*ok,5)/np.maximum(bl(ok,5),1e-2); L=L-(0.55*np.minimum(_lx+0.12,0)*_ax)[...,None]; _la=np.where(arm,np.maximum(_la,-0.75),_la); _la=_la*(1-_ax)+np.maximum(_la,-0.22)*_ax; _nn=np.maximum(np.exp(-0.5*(SB/0.009)**2)*stoff,np.maximum(1.8*np.exp(-0.5*(dn/0.012)**2)*ru,1.8*kz*np.exp(-0.5*(KP/0.30)**2))); L=L+(E('AOK',0.5)*_la*(1-0.5*_nn))[...,None]; print('AO Median',r.round(2))
L=L-(0.085*ss(0.28,0.42,PO[...,2])*stoff)[...,None]; _me=cv2.GaussianBlur(np.roll(z,55,1),(0,0),sigmaX=3.2,sigmaY=0.9); _me/=_me.std(); L=L+(0.016*f1+0.016*_me+0.006*f3)[...,None]
L=L[ix[0],ix[1]]   # Rand der Karte mit Stofffarbe füllen, sonst mischen kleine Mip-Stufen Dunkles in die Nahtkanten
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
C=np.exp(L); gr=C.mean(-1,keepdims=True); C=gr+(C-gr)*E('TEE_SAT',1.0); C=srgb(np.clip(lin(np.clip(C,0,255))*E('TEE_HELL',1.24),0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('tex.png')
lm=L.mean(-1).astype(np.float32); hh=np.clip(lm-D-bl(lm-D,5),-0.25,0.25)*1.1+0.16*hoehe; hh=hh.astype(np.float32); gx=cv2.Sobel(hh,cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh,cv2.CV_32F,0,1)/8; k=E('TEE_NRM',2.0); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); n=n[ix[0],ix[1]]; Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)[::-1]).save('normal.png')
i=np.exp(med)[None,None]*E('INN',0.80)*np.exp(0.05*f1[:1024,:1024,None]+0.03*f2[:1024,:1024,None]); Image.fromarray(np.clip(i,0,255).astype(np.uint8)).save('innen.png')
v_=np.linspace(1,0,1024)[:,None]; fA=0.12+0.88*ss(0.30,0.97,v_); Image.fromarray(np.clip(i*fA[...,None]*.38,0,255).astype(np.uint8)).save('innen_arm.png')
J=json.load(open('decal.json')); Z={}
for s,n in (('v','front'),('h','back')):
    b=J[n]; P=N.F['rumpf_'+s+'_Ph'].copy(); X_=N.X['rumpf_'+s]; k_=(P[...,0]>b['x0'])&(P[...,0]<b['x1'])&(P[...,1]>b['y0'])&(P[...,1]<b['y1']); g_=(1 if s=='v' else -1)*K*1.02; xm,zm=X_[...,0][k_],X_[...,2][k_]   # Druck gerade von vorn aufgelegt, in der Größe des Fotos
    P[...,0]=g_*(X_[...,0]-xm.mean())+P[...,0][k_].mean(); P[...,1]=-K*1.02*(X_[...,2]-zm.mean())+P[...,1][k_].mean()+(0.5 if s=='v' else -16.); print('Druck',n,'Mitte Foto',P[k_].mean(0).round(1)); U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-.01)&(U<1.01)&(V>-.01)&(V<1.01); i,j=np.where(m); Z['uv_'+s]=np.dstack([U,V]); Z['box_'+s]=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])])
np.savez('druck.npz',**Z)
