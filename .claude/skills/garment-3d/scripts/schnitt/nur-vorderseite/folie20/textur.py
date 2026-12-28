# Textur aus den Katalogfotos: jedes Texel kennt seine Fotolage. Druck entfernt (kommt als Decal), Ränder geschützt, Korn ergänzt.
import numpy as np, cv2, os, json
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt as edt
import netz as N
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
E=lambda k,d: float(os.environ.get(k,d)); W,H=N.ATW,N.ATH; rng=np.random.default_rng(4)
FLACH=E('TEE_FLACH',0.55); HELL=E('TEE_HELL',1.0)
def stoffkorn(P,h,w,seed):   # gleiche Körnung wie die Probe, ohne Wiederholung und Spiegelachsen
    from scipy.signal import fftconvolve
    P=P-P.mean((0,1)); z=np.random.default_rng(seed).normal(0,1,(h+P.shape[0]-1,w+P.shape[1]-1)).astype(np.float32); wi=np.outer(np.hanning(P.shape[0]),np.hanning(P.shape[1]))
    o=np.stack([fftconvolve(z,P[...,k]*wi,mode='valid') for k in range(3)],-1); return (o/o.std((0,1))*np.minimum(P.std((0,1)),1e9)).astype(np.float32)
QU=np.load('quilt.npy')
HR={'front':np.load('front2.npy'),'back':np.load('back2.npy')}; _P2={k:cv2.resize(np.load('printmask_%s.npy'%k),None,fx=2,fy=2) for k in HR}   # Fotos in doppelter Auflösung: feines Korn bleibt
def foto(n):   # Druck ist schon herausgenommen (rueckfoto.py); Rand: nach innen gelegene Pixel
    F=np.array(Image.open({'front':'front_leer','back':'back'}[n]+'.png').convert('RGB')).astype(np.float32); a=np.array(Image.open(n+'_rgba.png').split()[-1])>127
    good=cv2.erode(a.astype(np.uint8),cv2.getStructuringElement(2,(7,7)))>0; ix=edt(~good,return_distances=False,return_indices=True); return F[ix[0],ix[1]],a,None
# Rohbilder 2-fach vergrößert und leicht geschärft
def gross(F): G=cv2.resize(F,(2*F.shape[1],2*F.shape[0]),interpolation=cv2.INTER_CUBIC); return np.clip(G+(G-cv2.GaussianBlur(G,(0,0),1.6))*0.32,0,255)
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
PH={}
for n in ('front','back'):
    F,a,pm=foto(n); l=lin(F); Y=l.mean(-1); aa=a.astype(np.float32); med=np.median(Y[a])
    g=gaussian_filter(Y*aa,38)/np.maximum(gaussian_filter(aa,38),1e-3)   # breite Lichtverteilung: teilweise herausrechnen, weil das Modell selbst beleuchtet wird
    k=(med/np.maximum(g,1e-4))**FLACH; k=np.clip(k,0.6,1.8); Y2=Y*k
    dk=ss(0.10,0.55,Y2/med); _yy,_xx=np.mgrid[0:Y.shape[0],0:Y.shape[1]]; _dx=np.minimum(np.abs(_xx-262),np.abs(_xx-808)); _kf=0*Y   # Achselfalte bleibt wie im Foto fast schwarz
    f=(k*(1-0.35*_kf)*(1+(1-dk)*(0.9-0.75*_kf)))[...,None]      # tiefe Fotoschatten anheben
    PH[n]=np.log(np.maximum(gross(srgb(np.clip(l*f,0,1))),1))
    hq=np.log(np.maximum(HR[n],2)); hp=hq-cv2.GaussianBlur(hq,(0,0),1.7); lq=PH[n].mean(-1); lp=lq-cv2.GaussianBlur(lq,(0,0),1.7); m2=cv2.resize(cv2.erode(a.astype(np.uint8),np.ones((9,9))).astype(np.float32),None,fx=2,fy=2)*(1-np.clip(cv2.GaussianBlur(cv2.dilate(_P2[n],np.ones((9,9))),(0,0),3)*1.3,0,1)); PH[n]=PH[n]+(np.clip(hp,-.35,.35)-lp)[...,None]*m2[...,None]*E('TEE_HQ',.9); print(n,'Median lin %.4f'%med)
def raster(uv,vals):   # uv (n,m,2) 0..1, vals (n,m,k): Gitter in Texel (bilinear je Dreieck)
    n,m=uv.shape[:2]; out=np.zeros((H,W,vals.shape[-1]),np.float32); hit=np.zeros((H,W),bool); q=np.c_[uv[...,0].ravel()*W-0.5,uv[...,1].ravel()*H-0.5]; v=vals.reshape(-1,vals.shape[-1])
    i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    for t in T:
        p=q[t]; x0,y0=np.floor(p.min(0)-0.01).astype(int); x1,y1=np.ceil(p.max(0)+0.01).astype(int); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; k=(b>=-0.02)&(c>=-0.02)&(b+c<=1.02)&(X>=0)&(Y>=0)&(X<W)&(Y<H)
        if k.any(): B,C=b[k][:,None],c[k][:,None]; out[Y[k],X[k]]=v[t[0]]*(1-B-C)+v[t[1]]*B+v[t[2]]*C; hit[Y[k],X[k]]=True
    return out,hit
TEX=np.full((H,W,3),np.nan,np.float32); INS=np.zeros((H,W),np.int8); POS=np.zeros((H,W,3),np.float32); STR=np.ones((H,W),np.float32); TEX2=np.zeros((H,W,3),np.float32); NOR=np.zeros((H,W,3),np.float32); BAND=np.zeros((H,W),np.float32); R1=np.full((H,W),9.,np.float32); SEITE=np.zeros((H,W),np.float32); DT=np.full((H,W),9.,np.float32); MET=np.zeros((H,W,2),np.float32); NAHT=np.zeros((H,W,3),np.float32); NAHT[...,0]=1
for k,t in enumerate(N.T):
    Ph=N.F[t+'_Ph']; n='front' if N.SG[t]<0 else 'back'; X=N.X[t]
    dx=np.linalg.norm(np.gradient(X,axis=1),axis=2)/np.maximum(np.abs(np.linalg.norm(np.gradient(Ph,axis=1),axis=2)),1e-3)*870; dx0=dx; dy=np.linalg.norm(np.gradient(X,axis=0),axis=2)/np.maximum(np.linalg.norm(np.gradient(Ph,axis=0),axis=2),1e-3)*870; dx=np.maximum(dx,dy)   # Streckung Stoff/Foto
    cu=lambda A,ax: np.concatenate([np.zeros_like(np.take(A,[0],ax)),np.cumsum(np.linalg.norm(np.diff(A,axis=ax),axis=2),axis=ax).reshape(tuple(np.array(A.shape[:2])-(np.arange(2)==ax)))],ax) if 0 else np.concatenate([np.zeros((1,A.shape[1])) if ax==0 else np.zeros((A.shape[0],1)),np.cumsum(np.linalg.norm(np.diff(A,axis=ax),axis=2),axis=ax)],ax)
    lang=cu(X,1); hoch=cu(X,0)
    if t.startswith('rumpf'): r1=np.minimum(lang,lang[:,-1:]-lang); arm=np.arange(len(X))[:,None]>=N.NS-1; zeile=np.broadcast_to(hoch[:,:1],hoch.shape); dA=np.where(arm,r1,9.); dH=hoch
    else: dA=np.full(hoch.shape,9.); dH=hoch[-1:]-hoch; zeile=lang
    # Bänder (Saum, Armlochnaht): gestreckte Zone durch das gespiegelte echte Foto ersetzen, damit Stiche und Fältchen durchlaufen
    P2=Ph.copy(); ganz=lang[:,-1]
    def grenze(st_,arc):   # Bogenlänge vom Rand, ab der das Foto nicht mehr gestreckt ist
        k_=np.argmax(st_<1.45); return arc[k_]
    zr=np.arange(len(X)) if not t.startswith('rumpf') else np.arange(N.NS)
    sel=(dH.mean(1)<0.06)
    gl=np.median([grenze(dx0[r],lang[r]) for r in np.where(sel)[0]]); gr=np.median([grenze(dx0[r][::-1],(ganz[r]-lang[r])[::-1]) for r in np.where(sel)[0]])
    for r in np.where(sel)[0]:
        a_=lang[r]; q_=np.where(a_<gl,2*gl-a_,np.where(a_>ganz[r]-gr,2*(ganz[r]-gr)-a_,a_)); P2[r]=np.stack([np.interp(q_,a_,Ph[r,:,k_]) for k_ in range(2)],1)
    wb=1-ss(0.042,0.056,dH)
    if t.startswith('rumpf'):
        wa=np.zeros_like(dH)
        for sd in (0,1):
            jj=np.arange(X.shape[1]) if sd==0 else np.arange(X.shape[1])[::-1]; R_=np.arange(N.NS-1,len(X)); ed=X[R_,jj[0]]; al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ed,axis=0),axis=1))]; ph=Ph[R_,jj[0]]; stv=np.gradient(al)/np.maximum(np.linalg.norm(np.gradient(ph,axis=0),axis=1),1e-3)*870; kb=np.where(stv<1.5)[0]; kb=al[kb[kb<len(al)-3].max()]
            a2=np.where(al>kb,2*kb-al,al)
            for c_ in range(30):
                m_=al>kb; P2[R_[m_],jj[c_]]=np.stack([np.interp(a2[m_],al,Ph[R_,jj[c_],k_]) for k_ in range(2)],1); wa[R_[m_],jj[c_]]=(1-ss(0.007,0.012,r1[R_[m_],jj[c_]]))*ss(0.012,0.030,al[-1]-al[m_])
        wb=np.maximum(wb,wa)
        dT=np.where((N.u<=0.301)|(N.u>=0.699),hoch[-1]-hoch,9.)
    else: dT=np.full(hoch.shape,9.)
    o,h=raster(N.UVN[t],np.dstack([Ph,X,dx,dA,dH,zeile,lang,P2,wb,dT,np.minimum(lang,lang[:,-1:]-lang),N.norm(X,N.SG[t])])); NOR[h]=o[h][:,15:18]; SEITE[h]=(1-ss(0.07,0.15,np.minimum(o[h][:,9],1e3) if not t.startswith('rumpf') else o[h][:,14])); R1[h]=np.where(np.abs(o[h][:,8])<9,o[h][:,14],9.) if t.startswith('rumpf') else 9.; BAND[h]=o[h][:,12]; DT[h]=o[h][:,13]; MET[h]=np.c_[o[h][:,9],o[h][:,8]] if 0 else MET[h]
    TEX2[h]=np.stack([map_coordinates(PH[n][...,c],[o[h][:,11]*2+0.5,o[h][:,10]*2+0.5],order=1,mode='nearest') for c in range(3)],-1); dA_,dH_=o[h][:,6],o[h][:,7]; ty=np.where(dA_<0.012,1,np.where(dH_<0.045,2,0)); NAHT[h]=np.c_[np.where(ty==1,dA_,dH_),np.where(ty==1,o[h][:,8],o[h][:,9]),ty]; s=np.stack([map_coordinates(PH[n][...,c],[o[h][:,1]*2+0.5,o[h][:,0]*2+0.5],order=1,mode='nearest') for c in range(3)],-1); TEX[h]=s; INS[h]=k+1; POS[h]=o[h][:,2:5]; STR[h]=o[h][:,5]
kr=N.KR; kp=N.F['kragen_ph']; nk,mk=kr.shape[:2]; kp=kp.copy(); sl0=N._l
for a0,a1,vz in ((0,N.nf-1,0),(N.nf-1,nk,1)):
    idx=np.arange(a0,a1+1)%nk; q_=sl0[a0:a1+1]-sl0[a0]; Lg=q_[-1]; g=0.085 if vz==0 else 0.075; a_=np.where(q_<g,2*g-q_,np.where(q_>Lg-g,2*(Lg-g)-q_,q_)); alt=kp[idx].copy()
    if vz==1: alt[0]=alt[1]; alt[-1]=alt[-2]
    neu_=np.stack([[np.interp(a_,q_,alt[:,m_,k_]) for k_ in range(2)] for m_ in range(mk)],0).transpose(2,0,1); W_=idx if vz==0 else idx[1:-1]; kp[W_,:,:2]=neu_ if vz==0 else neu_[1:-1]
kp2=np.concatenate([kp,kp[:1]]); fl=kp2[...,2:3]; kr2=np.concatenate([kr,kr[:1]]); prof=N.F['prof'][:,0]; pj=np.broadcast_to(np.arange(mk)[None,:,None],(nk+1,mk,1)); si=np.broadcast_to(N._l[:,None,None],(nk+1,mk,1))
_a=np.arange(nk+1); _j=np.minimum(np.minimum(_a,nk-_a),np.abs(_a-(N.nf-1))); _e=np.minimum(np.minimum(N._l,N._l[-1]-N._l),np.abs(N._l-N._l[N.nf-1])); kw1=1-ss(0.045,0.085,_e)   # Stoß vorn/hinten am Kragen
_d0=np.roll(kr,-1,0)-np.roll(kr,1,0); _kn=np.cross(_d0,np.gradient(kr,axis=1)); _kn/=np.linalg.norm(_kn,axis=2,keepdims=True)+1e-9; _kn=np.concatenate([_kn,_kn[:1]])
o,h=raster(N.KUV,np.dstack([kp2[...,:2],fl,pj,si,np.broadcast_to(prof[None,:,None],(nk+1,mk,1)),np.broadcast_to(kw1[:,None,None],(nk+1,mk,1)),kr2,_kn])); q=o[h]; POS[h]=q[:,7:10]; NOR[h]=q[:,10:13]
s=np.zeros((h.sum(),3),np.float32); vorn=1-ss(0.02,0.98,q[:,2]); 
for n,w in (('front',vorn),('back',1-vorn)):
    s+=w[:,None]*np.stack([map_coordinates(PH[n][...,c],[q[:,1]*2+0.5,q[:,0]*2+0.5],order=1,mode='nearest') for c in range(3)],-1)
base=np.log(np.maximum(np.median(np.exp(TEX[INS==1]),0),1)); innen=ss(9.3,10.6,q[:,3]); _rp=q[:,4]+0.00025*np.sin(q[:,4]*310)+0.00015*np.sin(q[:,4]*997+2); _rw=np.cos(_rp*2*np.pi/0.00285); _rk=ss(0.10,0.20,q[:,5]); rip=(0.105*np.sign(_rw)*np.abs(_rw)**0.6-0.02)*_rk*(1-innen)+0.05*_rw*innen; _sm=np.zeros((H,W,3),np.float32); _sm[h]=s; _sw=cv2.GaussianBlur(h.astype(np.float32),(0,0),26); s=(cv2.GaussianBlur(_sm,(0,0),26)/np.maximum(_sw,1e-3)[...,None])[h]; s=base+(s-base)*0.30
s=s*(1-innen[:,None])+(base+0.16)*innen[:,None]+rip[:,None]; TEX[h]=s; INS[h]=7; sl_=q[:,4]; NAHT[h]=0
kn=-0.03-0.25*(1-ss(0.015,0.095,np.abs(q[:,7])))-0.16*np.exp(-0.5*((q[:,5]-0.0)/0.018)**2)+0.04*np.exp(-0.5*((q[:,5]-0.09)/0.036)**2)-0.05*np.exp(-0.5*((q[:,5]-0.17)/0.03)**2); KN=np.zeros((H,W),np.float32); KN[h]=kn

# Randbereiche: dort ist das Foto gestreckt -> echte Stoffprobe in richtigem Maßstab, Nähte an ihrer Lage nachgezogen
ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); L=TEX[ix[0],ix[1]]; st=STR[ix[0],ix[1]]; ins=INS[ix[0],ix[1]]; NA_=NAHT[ix[0],ix[1]]
med=np.median(L[INS==1],0)
w=ss(1.35,1.9,st)*(ins<7); lo0=cv2.GaussianBlur(L.mean(-1).astype(np.float32),(0,0),9); rn=SEITE[ix[0],ix[1]]; w=np.maximum(w,ss(0.5,0.9,med.mean()-lo0)*rn*(ins<3)); w=np.maximum(w,(1-ss(0.006,0.016,R1[ix[0],ix[1]]))*(ins<3)); w=cv2.GaussianBlur(np.maximum(w,cv2.GaussianBlur(w.astype(np.float32),(0,0),5)).astype(np.float32),(0,0),5)
_ws=np.maximum(cv2.GaussianBlur(w,(0,0),22),ss(0.75,1,w)*w)
AUS=np.zeros((H,W),np.float32); _GR,_AN=84,185   # Ärmel außen: Lichtsaum des Fotos vom Faltenbild trennen, Falten in ihrer Richtung bis zur Ärmelmitte auslaufen lassen
for _k in range(3,7):
    _m=INS==_k; _ys=np.where(_m.any(1))[0]; _y0,_y1=_ys[0],_ys[-1]+1; _xl=gaussian_filter(_m[_y0:_y1].argmax(1).astype(float),6,mode='nearest'); _nx_=430; _Y,_X=np.mgrid[0:_y1-_y0,0:_nx_].astype(np.float32); _xa=(_X+_xl[:,None]).astype(np.float32)
    _hol=lambda A,x_,y_: cv2.remap(A[_y0:_y1].astype(np.float32),x_,y_,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    _S=_hol(L,_xa,_Y); _M=(_hol(_m.astype(np.float32),_xa,_Y)>0.9).astype(np.float32); _bl=lambda A,sx,sy: cv2.GaussianBlur(A,(0,0),sigmaX=sx,sigmaY=sy)
    _LP=_bl(_S*_M[...,None],4,48)/np.maximum(_bl(_M,4,48),1e-3)[...,None]; _hm=_hol(((NA_[...,2]==2)*(1-ss(0.056,0.092,NA_[...,0]))).astype(np.float32),_xa,_Y); _HP=(_S-_LP)*(_M*(1-_hm))[...,None]
    _de=14*np.log1p(np.exp((_GR-_X)/14)); _vs=0 if _k<5 else (26 if _k==5 else -20); _st=1.15 if _k<5 else 0.80; _HE=cv2.remap(_HP,_X*(1 if _k<5 else 1.12)+_de*1.0,_Y+_vs*(1-ss(_GR,_AN,_X))-_de*(0.85 if _k<5 else 0.70),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); _wb=ss(2,45,_de)[...,None]; _HE=_HE*(1-_wb)+_bl(_HE,3.5,3.5)*_wb   # links der Grenze: Falte schräg nach oben weiterführen
    _hb=np.where((_M>0).any(0),(_M.shape[0]-1-(_M>0)[::-1].argmax(0)),_M.shape[0]-1).astype(float); _hb=gaussian_filter(_hb,12,mode='nearest')[None]; _ob_=ss(18,130,np.maximum(_hb-_Y,0)).astype(np.float32); _HE=_HE*_ob_[...,None]*np.where(_HE>0,0.60,1.0); _au=1-ss(_GR,_AN,_X);   # Falten beginnen weich unter der Naht, Lichtkanten halb so stark
    _fd=ss(8,_GR+18,_X); _ton=med+0.06; _N=_S*(1-_au[...,None])+(_ton+_st*_HE*_fd[...,None])*_au[...,None]
    _yy1,_xx1=np.where(_m[_y0:_y1]); _q=(_xx1-_xl[_yy1]).astype(np.float32); _se=_q<_nx_-2; _yy1,_xx1,_q=_yy1[_se],_xx1[_se],_q[_se]; _z=lambda A: np.stack([map_coordinates(A[...,c],[_yy1,np.maximum(_q,0)],order=1,mode='nearest') for c in range(3)],-1)
    L[_yy1+_y0,_xx1]=_z(_N); AUS[_yy1+_y0,_xx1]=1-ss(_GR,_AN,_q); _wn=1-ss(4,_GR*0.6,_q); _alt=_ws[_yy1+_y0,_xx1]; _ws[_yy1+_y0,_xx1]=np.where(_q<_AN+30,_wn,_alt)
AUS=AUS[ix[0],ix[1]]; L=L[ix[0],ix[1]]; _ws=_ws[ix[0],ix[1]]; w=np.where((ins>=3)&(ins<7),_ws,w)
kw=np.zeros_like(w); kw[h]=q[:,5+1]; w=np.where(ins==7,kw,w)[...,None]
import gewebe
# Stoffbild räumlich auftragen (vorn/Seite/oben je nach Richtung der Fläche): keine Verzerrung durch schräge Gitterlinien
_q=gewebe.quilt([QU],1400,1400,seed=21).astype(np.float32); PO=POS[ix[0],ix[1]]; _se=N.F['seam']; _dk=np.minimum(np.linalg.norm(PO-_se[0],axis=-1),np.linalg.norm(PO-_se[int(N.F['nf'])-1],axis=-1)); w=np.where((ins<7)[...,None],np.maximum(w,(1-ss(0.060,0.095,_dk))[...,None]),w); 
_yy,_xx=np.mgrid[0:H,0:W].astype(np.float32); _off=np.array([(0,0),(0,0),(.41,.83),(.9,.2),(.2,.55),(.66,1.1),(1.2,.35),(.7,.0)],np.float32)
for _k in range(1,7):   # Spiegelkanten des Stoffbilds aus jedem Schnittteil heraushalten
    _m=INS==_k; _off[_k]=(0.04+(_k*0.37)%0.45-_xx[_m].min()/N.PPM,0.04+(_k*0.23)%0.40-_yy[_m].min()/N.PPM); print('Stoff',_k,np.ptp(_xx[_m])/N.PPM,np.ptp(_yy[_m])/N.PPM)
_off=_off[np.clip(ins,0,7)]   # Abwicklung ist verzerrungsfrei: Stoffbild direkt darin auftragen, je Schnittteil versetzt
def _spg(a_,n_=1400): a_=np.mod(a_,2*(n_-1)); return np.where(a_>n_-1,2*(n_-1)-a_,a_).astype(np.float32)
probe=cv2.remap(_q,_spg((_xx/N.PPM+_off[...,0])*870),_spg((_yy/N.PPM+_off[...,1])*870),cv2.INTER_CUBIC)
_nx=np.where((ins>=3)&(ins<7),ss(0.80,0.95,np.abs(NOR[ix[0],ix[1]][...,0])),0)[...,None].astype(np.float32); probe=probe*(1-_nx)+cv2.remap(_q,_spg((PO[...,1]+0.31)*870),_spg((0.6-PO[...,2])*870),cv2.INTER_CUBIC)*_nx   # Ärmelaußenseite: Stoffbild läuft über den Umbruch durch
probe=probe+(probe-cv2.GaussianBlur(probe,(0,0),2.6))*0.5; _ob=ss(0.45,0.78,NOR[ix[0],ix[1]][...,2])*(ins<7); probe=probe*(1-0.35*_ob)[...,None]   # Schulter: ruhigere Maserung, weil sie von der Seite stark verkürzt erscheint
from scipy.spatial import cKDTree as _KDT
_dn=np.full((H,W),9.,np.float32); _nm=ins<3; _sr=np.vstack([_se,_se[:1]]); _sf=np.vstack([p_*(1-f_)+q_*f_ for p_,q_ in zip(_sr[:-1],_sr[1:]) for f_ in np.linspace(0,1,8)[:,None]]); _dn[_nm]=_KDT(_sf).query(PO[_nm],distance_upper_bound=0.05,workers=4)[0]
w=np.maximum(w,((1-ss(0.011,0.020,_dn))*_nm)[...,None])   # neben dem Kragen: ausgefranste Fotokante durch Stoff und eigene Naht ersetzen
ww=(1-w)*(ins[...,None]>0)+1e-3; b=np.stack([cv2.GaussianBlur(L[...,c]*ww[...,0],(0,0),sigmaX=42,sigmaY=30)/cv2.GaussianBlur(ww[...,0],(0,0),sigmaX=42,sigmaY=30) for c in range(3)],-1)
b=b*(1-AUS[...,None])+(med+0.06/0.55)*AUS[...,None]; ziel=b*0.55+med*0.45+probe
d,sl=NA_[...,0],NA_[...,1]; g_=lambda m,s_: np.exp(-0.5*((d-m)/s_)**2); das=0.55+0.45*np.sin(sl*2*np.pi/0.0042)
typ=NA_[...,2]
T2=TEX2[ix[0],ix[1]]; B2=BAND[ix[0],ix[1]][...,None]; dt=DT[ix[0],ix[1]]
n3=-0.42*np.exp(-0.5*(dt/0.0012)**2)+0.08*np.exp(-0.5*((dt-0.0042)/0.0015)**2)      # Schulternaht
_vk=(ins==1)[...,None]; ziel=ziel+n3[...,None]+(0.30*np.exp(-0.5*((_dn-0.0006)/0.0011)**2)-0.16*np.exp(-0.5*((_dn-0.0034)/0.0014)**2))[...,None]*_vk+(~_vk)*((-0.62*np.exp(-0.5*((_dn-0.0004)/0.0009)**2)+0.10*np.exp(-0.5*((_dn-0.0026)/0.0010)**2)-0.50*das*np.exp(-0.5*((_dn-0.0046)/0.0007)**2)+0.08*np.exp(-0.5*((_dn-0.0062)/0.0011)**2))*_nm)[...,None]
r1_=np.where(ins<3,R1[ix[0],ix[1]],9.); ziel=ziel+(-0.26*np.exp(-0.5*(r1_/0.0011)**2)+0.10*np.exp(-0.5*((r1_-0.0036)/0.0014)**2))[...,None]*((ins<3)&(typ!=1))[...,None]      # Seitennaht
t2l=np.stack([cv2.GaussianBlur(T2[...,c],(0,0),30) for c in range(3)],-1); T2=T2-0.5*(t2l-med)*(np.abs(t2l-med)<3); 
# Säume: Farbverlauf quer zum Saum aus dem ungestreckten Foto, darüber Stoffbild ohne Spiegelung und eigene Stiche
SAUMP={}
for typ_isl in (1,2,3,4,5,6):
    q_=(ins==typ_isl)&(typ==2)&(d<0.075); fr=q_&(w[...,0]<0.12)
    if fr.sum()<500: fr=q_
    k_=np.clip((d/0.00075).astype(int),0,99); cnt=np.bincount(k_[fr],minlength=100)+1e-6; pf=np.stack([np.bincount(k_[fr],weights=L[...,c][fr],minlength=100)/cnt for c in range(3)],1); ok_=cnt>20; pf=np.stack([np.interp(np.arange(100),np.where(ok_)[0],pf[ok_,c]) for c in range(3)],1); gl=np.stack([np.convolve(np.pad(pf[:,c],12,mode='edge'),np.ones(25)/25,mode='valid') for c in range(3)],1)
    SAUMP[typ_isl]=(0. if typ_isl>2 else 1.)*np.clip((pf-gl).mean(1,keepdims=True)*np.where((pf-gl).mean(1,keepdims=True)>0,np.ones(3),np.ones(3)),-0.5,0.5)*(0.85 if typ_isl>2 else 1); st_=SAUMP[{5:3,6:4}.get(typ_isl,typ_isl)][k_[q_]] if typ_isl>2 else (pf-gl)[k_[q_]]; hell=0*st_.mean(1); ziel[q_]+= 1.7*(st_+hell[:,None])*(1-ss(0.060,0.074,d[q_]))[:,None]
ziel=ziel+KN[...,None]
# Saumband: hinten ganz gezeichnet, vorn nur ein schmaler Übergang zwischen Foto und Zeichnung, damit die Naht nirgends abreißt
_hb=((typ==2)*np.where(ins>=3,1-ss(0.064,0.084,d),1-ss(0.050,0.066,d)))[...,None]; _wh=np.where((ins==2)|(ins==5)|(ins==6),1.0,np.where((ins==3)|(ins==4),1.0,w[...,0]))[...,None]; w=w*(1-_hb)+_wh*_hb
w=np.where((ins==7)[...,None],0,w); L=L+np.where(ins==7,KN[ix[0],ix[1]],0)[...,None]
L=L*(1-w)+ziel*w; dh=np.where(NA_[...,2]==2,NA_[...,0],9.); L=L-0.12*np.exp(-0.5*(dh/0.0016)**2)[...,None]
lo_=cv2.GaussianBlur(L.mean(-1).astype(np.float32),(0,0),16); rn=SEITE[ix[0],ix[1]]; rn=cv2.GaussianBlur(rn.astype(np.float32),(0,0),14); L=L+(np.clip((med.mean()-0.30)-lo_,0,2)*0.75*rn*(ins<3))[...,None]
_y=PO[...,1]; _z=PO[...,2]; _s=np.sign(PO[...,0]); _fb=(ins<3)*ss(0.45,0.8,np.abs(NOR[ix[0],ix[1]][...,0]))*ss(-0.41,-0.30,_z)*(1-ss(-0.05,0.10,_z)); _fk=lambda y0,b: np.where(_y<y0,np.exp(-0.5*((_y-y0)/(b*0.55))**2),np.exp(-0.5*((_y-y0)/b)**2))
_g=lambda y0,b: np.exp(-0.5*((_y-y0)/b)**2); _y1=-0.030+0.06*(_z+0.2)*_s+0.004*np.sin(_z*15); _y2=0.034-0.09*(_z+0.2)+0.004*np.sin(_z*12+1)   # gleiche Lage wie die Falten der Form
L=L+E('TEE_FLL',0.3)*(_fb*(-0.42*_g(_y1,0.0085)+0.34*_g(_y1-0.017,0.0080)+0.20*_g(_y1+0.017,0.010)-0.40*_g(_y2,0.0090)+0.34*_g(_y2+0.018,0.0080)))[...,None]
z=rng.normal(0,1,(H,W)).astype(np.float32); f1=cv2.GaussianBlur(z,(0,0),0.8); f1/=f1.std(); f2=cv2.GaussianBlur(np.roll(z,99,0),(0,0),sigmaX=2.2,sigmaY=3.4); f2/=f2.std(); f3=cv2.GaussianBlur(np.roll(z,777,1),(0,0),9); f3/=f3.std()

# einheitlicher Farbton: Hell-Dunkel folgt überall demselben Farbgang wie im Foto
KC=np.ones(3,np.float32); lw=np.stack([cv2.GaussianBlur(L[...,c].astype(np.float32),(0,0),14) for c in range(3)],-1); gg=lw.mean(-1,keepdims=True); L=L+(med+(gg-med.mean())*KC-lw)*np.where(ins==7,0.6,0.9)[...,None]
# feine, scharfe Adern der Waschung (Zellmuster mit verzogenen Koordinaten): das Foto löst sie nicht auf
from scipy.spatial import cKDTree
rau=lambda s_,sd: (lambda q_: q_/q_.std())(cv2.GaussianBlur(np.random.default_rng(sd).normal(0,1,(H//4+1,W//4+1)).astype(np.float32),(0,0),s_/4)); up=lambda q_: cv2.resize(q_,(W,H),interpolation=cv2.INTER_CUBIC)
ok3=(INS>0)&(INS<7); p3=POS[ok3].astype(np.float64); ad=np.zeros((H,W),np.float32); r2=np.random.default_rng(12); lo3,hi3=p3.min(0)-0.02,p3.max(0)+0.02
wv=lambda f_,a_: a_*np.stack([np.sin(p3@(r2.normal(0,1,3)*f_)+r2.uniform(0,6.28))+np.sin(p3@(r2.normal(0,1,3)*f_*1.7)+r2.uniform(0,6.28)) for _ in range(3)],1); p3=p3+wv(230,.0011)+wv(520,.0006)
for zell,am,br in ((0.0150,1.0,.00060),(0.0085,0.6,.00050)):
    n_=int(np.prod(hi3-lo3)/zell**3); P_=r2.uniform(lo3,hi3,(n_,3)); P_=P_[cKDTree(p3[::60]).query(P_,distance_upper_bound=0.05,workers=4)[0]<0.05]; dd,ii=cKDTree(P_).query(p3,k=2,workers=4); a_,b_=ii.min(1),ii.max(1); hel=np.modf(np.sin(a_*12.9898+b_*78.233)*43758.5453)[0]; hel=np.clip(np.abs(hel)*1.25-0.10,0,1)
    ad[ok3]+=(am*np.exp(-0.5*((dd[:,1]-dd[:,0])/(2*br))**2)*hel).astype(np.float32)
LM=L.mean(-1); mi=cv2.GaussianBlur(LM,(0,0),4)-cv2.GaussianBlur(LM,(0,0),18); mi/=mi[ins<7].std(); ad*=np.clip(0.75+0.6*mi,0.1,2.0)*np.clip(0.75+0.35*up(rau(60,7)),0.2,1.4)*np.clip(0.8+0.4*up(rau(5,8)),0,1.4); KM=ad*(1-0.35*_ob)*E('TEE_ADER',0.0)*np.where(ins==7,0.25,1); lk=np.ones(3,np.float32); L=L+KM[...,None]*lk
# Armlochnaht: Kehle, ausgewaschene Kante und Steppstich wie im Foto
_am=(typ==1)&(ins<3); _sp=np.clip(0.9+0.32*up(rau(4,31)),0.45,1.15); _da=0.35+0.65*(np.sin(sl*2*np.pi/0.0040)>-0.3); _hl=np.maximum(L.mean(-1)-(med.mean()+0.45),0)*_am*(1-ss(0.010,0.018,d)); L=L-0.7*_hl[...,None]; L=L+(( -0.34*g_(0.0,0.0011)+0.16*g_(0.0034,0.0018)*_sp)*_am)[...,None]
_v=ss(0.24,0.32,PO[...,2])*(ins<3)*(1-(_dk<0.05)); _lm=L.mean(-1).astype(np.float32); _bp=cv2.GaussianBlur(_lm,(0,0),10)-cv2.GaussianBlur(_lm,(0,0),70); L=L-(0.55*np.maximum(_bp-0.03,0)*_v+0.65*np.minimum(_bp+0.03,0)*_v)[...,None]   # Schulter: keine Glanzflecken
_ub=((1-ss(0.355,0.390,PO[...,2]))*ss(0.28,0.31,PO[...,2])).astype(np.float32); _vs=(ss(0.20,0.27,PO[...,2])*(ins==1)*ss(0.09,0.13,np.abs(PO[...,0]))*(1-ss(0.0,1.0,w[...,0]))).astype(np.float32); _lm=L.mean(-1).astype(np.float32); _g4=cv2.GaussianBlur(_lm,(0,0),4); _g14=cv2.GaussianBlur(_lm,(0,0),14); _g60=cv2.GaussianBlur(_lm,(0,0),60); L=L-(_vs*(0.90*(_g4-_g14)+(0.55+0.40*_ub)*np.minimum(_g14-_g60,0)))[...,None]   # Schulterflecken: halber Kontrast, Ränder weich
_sa=(ins>=3)&(ins<7); _bp=cv2.GaussianBlur(_lm,(0,0),5)-cv2.GaussianBlur(_lm,(0,0),60); L=L-(0.40*np.maximum(_bp-0.06,0)*_sa)[...,None]
_hz=PO[...,2][(ins==2)&(typ==2)&(d<0.004)].mean(); _hu=PO[...,2]-_hz; _sei=(ins<3)*np.maximum((ins==2)*1.0,ss(0.17,0.215,np.abs(PO[...,0]))); _lm=L.mean(-1).astype(np.float32); _bp=cv2.GaussianBlur(_lm,(0,0),5)-cv2.GaussianBlur(_lm,(0,0),75); L=L-(0.75*_bp*_sei*(1-ss(0.035,0.115,_hu)))[...,None]   # Falten laufen über dem Saum weich aus
_pf=SAUMP[1].mean(1); _hs=(12+int(np.argmin(_pf[12:75])))*0.00075; print('Saumnaht mm',round(_hs*1e3,1)); _ns=0.75+0.25*np.sin(sl*2*np.pi/0.0036); _hn=(-0.20*g_(_hs,0.0011)*_ns+0.10*g_(_hs-0.0036,0.0016)-0.13*g_(_hs-0.0068,0.0010)*_ns+0.05*g_(_hs+0.0045,0.0022))*(typ==2)*(ins<3)*np.where(ins==2,1.0,np.maximum(w[...,0],ss(0.10,0.17,np.abs(PO[...,0])))); L=L+0.5*_hn[...,None]   # Doppelnaht am Saum rundum
L=L+(0.30*np.exp(-0.5*(np.maximum(d,0)/0.0016)**2)*(typ==2))[...,None]   # Stoffkante am Saum fängt etwas Licht
_ax=np.abs(NOR[ix[0],ix[1]][...,0]); _sr2=((ins<3)*np.where(ins==2,ss(0.30,0.62,_ax),ss(0.45,0.95,_ax))*(1-ss(0.10,0.20,PO[...,2]))).astype(np.float32); _yw=-PO[...,1]+0.016*np.sin(PO[...,2]*41+0.6)+0.010*np.sin(PO[...,2]*83+2); _sr2=np.maximum(_sr2,((ins==1)*(1-ss(0.045,0.138,_yw))*(1-ss(0.10,0.20,PO[...,2]))).astype(np.float32)); _yh=PO[...,1]+0.018*np.sin(PO[...,2]*37+1.9)+0.010*np.sin(PO[...,2]*79+0.4); _sr2=np.maximum(_sr2,((ins==2)*(1-ss(0.030,0.112,_yh))*(1-ss(0.10,0.20,PO[...,2]))).astype(np.float32)); _sr2=cv2.GaussianBlur(_sr2,(0,0),22)*(ins<3)*(1-(typ==2)*(1-ss(0.034,0.046,d)))
_lm=L.mean(-1).astype(np.float32); _msk=(ins>0).astype(np.float32); _bl2=lambda a_,s_: cv2.GaussianBlur(a_,(0,0),s_); _br=_bl2(_lm,5)-_bl2(_lm,95); L=L-(0.88*_br*_sr2)[...,None]   # Seite: abgebrochene Fotofalten raus, ruhiger Stoff
_w=lambda p_,l_: 0.35+0.65*ss(-0.35,0.35,np.sin(sl*2*np.pi/l_+p_)); _am2=(typ==2)*(ins>=3)*(ins<7)
L=L+0.0*((-0.46*g_(0.0215,0.0008)*_w(0,0.0034)+0.20*g_(0.0245,0.0013)-0.40*g_(0.0276,0.0007)*_w(1.7,0.0030)+0.10*g_(0.0290,0.0010))*_am2)[...,None]
_hn2=(-0.34*g_(_hs,0.0008)*_w(0,0.0034)+0.14*g_(_hs-0.0032,0.0013)-0.26*g_(_hs-0.0064,0.0007)*_w(1.2,0.0032))*(typ==2)*(ins<3); L=L+0.25*_hn2[...,None]
# Polo: Schlagschatten unter dem Kragenblatt, Knopfloch am rechten Steg
_pz=np.load('polo.npz'); _Lk=_pz['L']; _fe=lambda P_: np.vstack([P_[:-1]*(1-t_)+P_[1:]*t_ for t_ in np.linspace(0,1,6)[:-1]]); _nk=(ins<3)&(PO[...,2]>0.25)
def _nahe(P_): d_=np.full((H,W),9.,np.float32); d_[_nk]=_KDT(_fe(P_)).query(PO[_nk],distance_upper_bound=0.06,workers=4)[0]; return np.minimum(d_,9)
_du=np.minimum(_nahe(_Lk[0,4:]),_nahe(_Lk[-1,4:])); _da2=_nahe(_Lk[:,-1]); _pxx=((PO[...,0]*870+533)-177.9)/.635; _pyy=((505+13-870*(PO[...,2]*np.cos(np.radians(8))+PO[...,1]*np.sin(np.radians(8))))-57)/.635
def _lage(P_):   # Abstand und Lage entlang der Blattunterkante (0 = Knopfleiste, 1 = Spitze)
    F_=_fe(P_); d_=np.full((H,W),9.,np.float32); q_=np.zeros((H,W),np.float32); a_,b_=_KDT(F_).query(PO[_nk],distance_upper_bound=0.06,workers=4); d_[_nk]=np.minimum(a_,9); u_=np.arange(len(F_)).reshape(6-1,-1).T.ravel() if 0 else np.tile(np.arange(len(P_)-1),5)/(len(P_)-1); q_[_nk]=np.append(u_,0)[b_]; return d_,q_
_d1,_q1=_lage(_Lk[0,2:]); _d2,_q2=_lage(_Lk[-1,2:]); _qq=np.where(_d1<_d2,_q1,_q2); _du=np.minimum(_d1,_d2); _rs=0.0125-0.0085*_qq
_ve=np.exp(-(_dn/0.0065)**2)   # Stegende neben der Ausschnittkante bleibt hell und sichtbar
L=L-(np.where(ins==1,1,0)*(2.3-0.8*_qq)*(1-.8*_ve)*np.exp(-(_du/(_rs*1.15))**1.5))[...,None]
def _strich(a_,b_,w_,am):   # weiche Linie zwischen zwei Fotopunkten
    e_=np.subtract(b_,a_); t_=np.clip(((_pxx-a_[0])*e_[0]+(_pyy-a_[1])*e_[1])/(e_@e_),0,1); return am*np.exp(-(((_pxx-a_[0]-t_*e_[0])**2+(_pyy-a_[1]-t_*e_[1])**2)/w_**2))*(ins==1)
L=L+(_strich((607,235),(641,196),1.5,.30)+_strich((606,239),(641,214),1.6,-.20)+_strich((605,242),(639,218),1.6,.16)+_strich((533,421),(597,421),1.3,-.42)+_strich((533,424),(597,424),1.5,.16)+_strich((534,439.5),(596,439.5),1.0,-.20))[...,None]   # Ansatznaht des Stegs beidseits, Kante der unteren Leiste
for _kx,_ky,_kr in ((561,334,9.6),(497,229,9.6)): _rk=np.hypot(_pxx-_kx+.8,_pyy-_ky-1.6); L=L-((ins==1)*.75*np.exp(-(np.maximum(_rk-_kr,0)/2.6)**2))[...,None]   # Schatten der Knöpfe
_fk=np.array([(565.5,286),(555.5,300),(546,320),(539.5,345),(536,369),(533.2,423)]); _d3=np.full((H,W),99.,np.float32); _s3=np.ones((H,W),np.float32)
for _p,_q0 in zip(_fk[:-1],_fk[1:]):   # obere Leiste liegt über der unteren: Kante vom Ausschnitt zum ersten Knopf
    _e0=_q0-_p; _l0=np.hypot(*_e0); _tt=np.clip(((_pxx-_p[0])*_e0[0]+(_pyy-_p[1])*_e0[1])/_l0**2,0,1); _dx,_dy=_pxx-_p[0]-_tt*_e0[0],_pyy-_p[1]-_tt*_e0[1]; _dd=np.hypot(_dx,_dy); _mm=_dd<_d3; _d3=np.where(_mm,_dd,_d3); _s3=np.where(_mm,np.sign(_dx*_e0[1]-_dy*_e0[0]),_s3)
_sd=_d3*_s3   # Vorzeichen: eine Seite dunkel (Schatten), andere hell (Kante)
_sd=_sd*np.sign(_sd[(np.abs(_pxx-556)<1)&(np.abs(_pyy-318)<1)&(ins==1)].mean())
L=L+((ins==1)*((-0.55*np.exp(-((_sd+2.0)/2.2)**2)+0.16*np.exp(-((_sd-1.4)/1.6)**2))*(1-ss(405,425,_pyy))))[...,None]-(0.42*np.exp(-(_da2/0.0040)**1.4)*np.where(ins<3,1,0))[...,None]
_ux,_uy=_pxx-620,_pyy-221.5; _v1=0.50*_ux-0.866*_uy; _u1=0.866*_ux+0.50*_uy; L=L+0*_u1[...,None]   # Knopfloch am rechten Steg
_af=((ins>=3)&(ins<5)).astype(np.float32); _lm=L.mean(-1).astype(np.float32); _gb=lambda s_: cv2.GaussianBlur(_lm*_af,(0,0),s_)/np.maximum(cv2.GaussianBlur(_af,(0,0),s_),1e-3); _be=np.clip(_gb(4)-_gb(60),-.8,.35); L=L+(0.55*np.where(_be<0,_be,0.7*_be)*_af*(typ!=2))[...,None]   # Ärmelfalten vorn so kräftig wie im Foto
L=L+(0.13*(ins==2)*np.exp(-(PO[...,0]/0.085)**2-((PO[...,2]-0.415)/0.038)**2))[...,None]   # kein dunkler Fleck unter dem Kragen hinten
_px=_xx/N.PPM*2*np.pi/0.0021; _py=_yy/N.PPM*2*np.pi/0.0021; _ph1,_ph2=cv2.GaussianBlur(np.roll(z,313,0),(0,0),7),cv2.GaussianBlur(np.roll(z,517,1),(0,0),7); _ph1/=_ph1.std(); _ph2/=_ph2.std(); _pm=cv2.GaussianBlur(np.roll(z,41,1),(0,0),2.6); _pm/=_pm.std(); PIQ=(np.cos(_px+.55*_ph1)*np.cos(_py+.55*_ph2)*np.clip(1+.45*_pm,0,2.2)).astype(np.float32); L=L+(E('TEE_PIQ',0.17)*PIQ*(ins<7)*(1-0.4*_ob))[...,None]   # Piqué: feines versetztes Zellmuster, rund 2 mm
_bu=(typ==2)&(ins>=3)&(ins<7); _rb=_bu*(d<0.0255); L=L+((-0.70*np.exp(-0.5*((d-0.0262)/0.0008)**2)-0.22*np.exp(-np.maximum(d-0.0262,0)/0.0035)*(d>=0.0262)+0.14*np.exp(-0.5*((d-0.0238)/0.0014)**2))*_bu+(0.085*np.cos(sl*2*np.pi/0.0019)-0.5*0.17*PIQ)*_rb)[...,None]
korn=0.034*f1+(0.012)*f2+(0.004+0.008*w[...,0])*f3; L=L+korn[...,None]
C=np.exp(L); C=C.mean(-1); np.save('ton.npy',float(np.median(C[ins==1]))); from farbe import navy; C=navy(C)
_rl=np.load('rot.npy'); _sx,_sy=_pxx.astype(np.float32),_pyy.astype(np.float32); _nx1=np.interp(_pyy,[186,199,220,245,277,312,345,378,420,424],[452,463.5,479,494,506,517,523,528,532,533]); _xr1=np.interp(_pyy,[285,300,320,345,369,423,426],[568,555.5,546,539.5,536,533.2,533]); _vf=ins==1
_wr=(ss(-.5,.5,_pxx-_nx1)*np.where(_pyy>285.5,1-ss(-.5,.5,_pxx-_xr1),(_pxx<567))*(_pyy<424)*(_pyy>180)*_vf).astype(np.float32); _sr=cv2.remap(_rl,_sx,_sy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
_dn1=_pxx-_nx1; _ks=np.array([(500,203.5),(508,204),(513.5,213),(530,237),(543,252),(556,270),(566,285.5)],float); _dv=np.full((H,W),99.,np.float32)
for _p,_q0 in zip(_ks[:-1],_ks[1:]): _e0=_q0-_p; _tt=np.clip(((_pxx-_p[0])*_e0[0]+(_pyy-_p[1])*_e0[1])/(_e0@_e0),0,1); _dv=np.minimum(_dv,np.hypot(_pxx-_p[0]-_tt*_e0[0],_pyy-_p[1]-_tt*_e0[1]))
_dS=np.maximum(_xr1-_pxx,0); _lr=.6*np.clip(_sr,-.7,.25)+1.1*korn+.10*np.cos(_px*.9)*np.cos(_py*.9)-.10*np.exp(-((_dv-2.6)/.6)**2)+.10*np.exp(-((_dv-1.0)/.9)**2)-.35*np.exp(-(_dS/3.2)**1.4)*(_pyy>287)-(.9*np.exp(-(_du/(_rs*.75))**1.5))-.25*np.exp(-(np.maximum(_dn1,0)/1.6)**2)
for _kx,_ky,_kr in ((497,229,9.6),): _rk=np.hypot(_pxx-_kx+.8,_pyy-_ky-1.8); _lr=_lr-.75*np.exp(-(np.maximum(_rk-_kr,0)/2.6)**2)
from farbe import ROT; C=C*(1-_wr[...,None])+srgb(np.clip(lin(ROT)*np.exp(2.2*_lr)[...,None]/HELL,0,1))*_wr[...,None]
C=srgb(np.clip(lin(np.clip(C,0,255))*HELL,0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('tex.png')
# Feine Normalen aus Korn und Nähten
L=L.astype(np.float32); hh=(L.mean(-1)-cv2.GaussianBlur(L.mean(-1),(0,0),5)); hh=np.clip(hh,-0.25,0.25)*1.0; gx=cv2.Sobel(hh,cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh,cv2.CV_32F,0,1)/8; k=E('TEE_NRM',1.3); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)[::-1]).save('normal.png')
i=np.exp(med)[None,None]*np.exp(0.05*f1[:1024,:1024,None]+0.03*f2[:1024,:1024,None])*1.0; i=navy(i.mean(-1)*E('PO_INN',0.40)); Image.fromarray(np.clip(i,0,255).astype(np.uint8)).save('innen.png')
_vA=np.linspace(1,0,1024)[:,None]; _fA=0.12+0.50*ss(0.45,1.0,_vA); _iA=i*_fA[...,None]; Image.fromarray(np.clip(_iA,0,255).astype(np.uint8)).save('innen_arm.png')   # oben im Bild = Saum, unten = Armloch
# Druck: Lage aus dem Foto
J=json.load(open('decal.json')); D={}
for k_,(g_s,dy_) in {'front':(0.95,0),'back':(0.95,0)}.items():   # Druck liegt näher an der Kamera als der Umriss: ohne Korrektur wirkt er 7 bis 8 % zu groß
    if k_ not in J: continue
    b_=J[k_]; mx,my=(b_['x0']+b_['x1'])/2,(b_['y0']+b_['y1'])/2; J[k_]={q:(mx if q[0]=='x' else my)+(b_[q]-(mx if q[0]=='x' else my))*g_s+(dy_ if q[0]=='y' else 0) for q in b_}
def gerade(X,P,b):   # Druck als ebenes Bild von vorn auflegen: gerade Schrift bleibt auch neben der Schulter gerade
    al=np.radians(8.); m=(P[...,0]>b['x0'])&(P[...,0]<b['x1'])&(P[...,1]>b['y0'])&(P[...,1]<b['y1']); s=X[...,2]*np.cos(al)-np.abs(X[...,1])*np.sin(al); ax=np.polyfit(X[m][:,0],P[m][:,0],1); ay=np.polyfit(s[m],P[m][:,1],1); Q=np.stack([np.polyval(ax,X[...,0]),np.polyval(ay,s)],-1); print('Druck gerade, Abweichung px',np.abs(Q-P)[m].max(0).round(1)); return Q
for s_,n in [q for q in (('v','front'),('h','back')) if q[1] in J]:
    b=J[n]; P=N.F[('rumpf_' if len(s_)==1 else 'arm_')+s_+'_Ph']; _X=N.F['rumpf_'+s_+'_X'] if len(s_)==1 else None; P=P if _X is None else gerade(_X,P,b); U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-0.01)&(U<1.01)&(V>-0.01)&(V<1.01); i,j=np.where(m); D['uv_'+s_]=np.dstack([U,V]); D['box_'+s_]=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])])
np.savez('druck.npz',**D)
