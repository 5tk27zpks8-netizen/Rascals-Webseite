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
def foto(n):   # Druck ist schon herausgenommen (rueckfoto.py); Rand: nach innen gelegene Pixel
    F=np.array(Image.open({'front':'front_leer','back':'back'}[n]+'.png').convert('RGB')).astype(np.float32); a=np.array(Image.open(n+'_rgba.png').split()[-1])>127
    good=cv2.erode(a.astype(np.uint8),cv2.getStructuringElement(2,(7,7)))>0; ix=edt(~good,return_distances=False,return_indices=True); return F[ix[0],ix[1]],a,None
# Rohbilder 2-fach vergrößert und leicht geschärft
def gross(F): G=cv2.resize(F,(2*F.shape[1],2*F.shape[0]),interpolation=cv2.INTER_CUBIC); return np.clip(G+(G-cv2.GaussianBlur(G,(0,0),1.6))*0.32,0,255)
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
HR=np.load('front2.npy'); _P2=cv2.resize(np.load('printmask_front.npy'),None,fx=2,fy=2)   # Vorderfoto in doppelter Auflösung: feines Korn und Stiche bleiben erhalten
PH={}
for n in ('front','back'):
    F,a,pm=foto(n); l=lin(F); Y=l.mean(-1); aa=a.astype(np.float32); med=np.median(Y[a])
    g=gaussian_filter(Y*aa,38)/np.maximum(gaussian_filter(aa,38),1e-3)   # breite Lichtverteilung: teilweise herausrechnen, weil das Modell selbst beleuchtet wird
    k=(med/np.maximum(g,1e-4))**FLACH; k=np.clip(k,0.6,1.8); Y2=Y*k
    dk=ss(0.10,0.55,Y2/med); _yy,_xx=np.mgrid[0:Y.shape[0],0:Y.shape[1]]; _dx=np.minimum(np.abs(_xx-262),np.abs(_xx-808)); _kf=0*Y   # Achselfalte bleibt wie im Foto fast schwarz
    f=(k*(1-0.35*_kf)*(1+(1-dk)*(0.9-0.75*_kf)))[...,None]      # tiefe Fotoschatten anheben
    PH[n]=np.log(np.maximum(gross(srgb(np.clip(l*f,0,1))),1))
    if n=='front':   # Hochfrequenz aus dem großen Foto ergänzen, außer am Logo und am Rand
        hq=np.log(np.maximum(HR,2)); hp=hq-cv2.GaussianBlur(hq,(0,0),1.7); lq=PH[n].mean(-1); lp=lq-cv2.GaussianBlur(lq,(0,0),1.7); m2=cv2.resize(cv2.erode(a.astype(np.uint8),np.ones((9,9))).astype(np.float32),None,fx=2,fy=2)*(1-np.clip(cv2.GaussianBlur(cv2.dilate(_P2,np.ones((9,9))),(0,0),3)*1.3,0,1)); PH[n]=PH[n]+(np.clip(hp,-.35,.35)-lp)[...,None]*m2[...,None]*E('TEE_HQ',.9); print(n,'Median lin %.4f'%med)
def raster(uv,vals):   # uv (n,m,2) 0..1, vals (n,m,k): Gitter in Texel (bilinear je Dreieck)
    n,m=uv.shape[:2]; out=np.zeros((H,W,vals.shape[-1]),np.float32); hit=np.zeros((H,W),bool); q=np.c_[uv[...,0].ravel()*W-0.5,uv[...,1].ravel()*H-0.5]; v=vals.reshape(-1,vals.shape[-1])
    i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    for t in T:
        p=q[t]; x0,y0=np.floor(p.min(0)-0.01).astype(int); x1,y1=np.ceil(p.max(0)+0.01).astype(int); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; k=(b>=-0.02)&(c>=-0.02)&(b+c<=1.02)&(X>=0)&(Y>=0)&(X<W)&(Y<H)
        if k.any(): B,C=b[k][:,None],c[k][:,None]; out[Y[k],X[k]]=v[t[0]]*(1-B-C)+v[t[1]]*B+v[t[2]]*C; hit[Y[k],X[k]]=True
    return out,hit
TEX=np.full((H,W,3),np.nan,np.float32); INS=np.zeros((H,W),np.int8); POS=np.zeros((H,W,3),np.float32); STR=np.ones((H,W),np.float32); TEX2=np.zeros((H,W,3),np.float32); NOR=np.zeros((H,W,3),np.float32); BAND=np.zeros((H,W),np.float32); R1=np.full((H,W),9.,np.float32); SEITE=np.zeros((H,W),np.float32); DT=np.full((H,W),9.,np.float32); PHX=np.zeros((H,W,2),np.float32); ARMZ=np.zeros((H,W),bool); MET=np.zeros((H,W,2),np.float32); NAHT=np.zeros((H,W,3),np.float32); NAHT[...,0]=1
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
    TEX2[h]=np.stack([map_coordinates(PH[n][...,c],[o[h][:,11]*2+0.5,o[h][:,10]*2+0.5],order=1,mode='nearest') for c in range(3)],-1); dA_,dH_=o[h][:,6],o[h][:,7]; ty=np.where(dA_<0.012,1,np.where(dH_<0.045,2,0)); NAHT[h]=np.c_[np.where(ty==1,dA_,dH_),np.where(ty==1,o[h][:,8],o[h][:,9]),ty]; s=np.stack([map_coordinates(PH[n][...,c],[o[h][:,1]*2+0.5,o[h][:,0]*2+0.5],order=1,mode='nearest') for c in range(3)],-1); TEX[h]=s; PHX[h]=o[h][:,:2]; ARMZ[h]=o[h][:,6]<8.5; INS[h]=k+1; POS[h]=o[h][:,2:5]; STR[h]=o[h][:,5]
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
base=np.log(np.maximum(np.median(np.exp(TEX[INS==1]),0),1)); innen=ss(9.3,10.6,q[:,3]); _rp=q[:,4]+0.00025*np.sin(q[:,4]*310)+0.00015*np.sin(q[:,4]*997+2); _rw=np.cos(_rp*2*np.pi/0.00285); _rk=ss(0.10,0.20,q[:,5]); rip=(0.035*np.sign(_rw)*np.abs(_rw)**0.6-0.02)*_rk*(1-innen)+0.05*_rw*innen; _sm=np.zeros((H,W,3),np.float32); _sm[h]=s; _sw=cv2.GaussianBlur(h.astype(np.float32),(0,0),26); s=(cv2.GaussianBlur(_sm,(0,0),26)/np.maximum(_sw,1e-3)[...,None])[h]; s=base+(s-base)*0.30
s=(s-.12)*(1-innen[:,None])+(base+0.16-((E('TEE_KI',.5)+.9*ss(.030,.095,np.abs(q[:,7])))[:,None]))*innen[:,None]+rip[:,None]; TEX[h]=s; INS[h]=7; sl_=q[:,4]; NAHT[h]=0
kn=-0.03-0.08*(1-ss(0.015,0.095,np.abs(q[:,7])))-0.05*np.exp(-0.5*((q[:,5]-0.0)/0.018)**2)+0.04*np.exp(-0.5*((q[:,5]-0.09)/0.036)**2)-0.05*np.exp(-0.5*((q[:,5]-0.17)/0.03)**2); KN=np.zeros((H,W),np.float32); KN[h]=kn

# Randbereiche: dort ist das Foto gestreckt -> echte Stoffprobe in richtigem Maßstab, Nähte an ihrer Lage nachgezogen
ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); L=TEX[ix[0],ix[1]]; st=STR[ix[0],ix[1]]; ins=INS[ix[0],ix[1]]; NA_=NAHT[ix[0],ix[1]]
med=np.median(L[INS==1],0)
w=np.where(ins<3,ss(3.2,5.5,st),ss(1.35,1.9,st))*(ins<7); lo0=cv2.GaussianBlur(L.mean(-1).astype(np.float32),(0,0),9); rn=SEITE[ix[0],ix[1]]; w=np.maximum(w,ss(0.8,1.3,med.mean()-lo0)*rn*(ins<3)); ARMZ=ARMZ[ix[0],ix[1]]; w=np.maximum(w,(1-ss(0.006,0.016,R1[ix[0],ix[1]]))*(ins<3)*(~ARMZ)); w=cv2.GaussianBlur(np.maximum(w,cv2.GaussianBlur(w.astype(np.float32),(0,0),5)).astype(np.float32),(0,0),5)
_ws=np.maximum(cv2.GaussianBlur(w,(0,0),22),ss(0.75,1,w)*w)
AUS=np.zeros((H,W),np.float32); _GR,_AN=84,185   # Ärmel außen: Lichtsaum des Fotos vom Faltenbild trennen, Falten in ihrer Richtung bis zur Ärmelmitte auslaufen lassen
_CG=np.zeros((H,W,3),np.float32); _CD={}; _ZR=np.zeros((H,W),np.float32); _PR={}; _zg=np.linspace(-.52,.45,1200)
from scipy.spatial import cKDTree as _K0
for _k in range(3,7):   # Höhe entlang der Ärmelachse (unabhängig von der Beugung)
    _t=N.T[_k-1]; _g=N.X[_t]; _mz=np.repeat(.5*(_g[:,0,2]+_g[:,-1,2])[:,None],_g.shape[1],1); _ax=np.gradient(_g.mean(1),axis=0); _ax/=np.linalg.norm(_ax,axis=1,keepdims=True); _m=INS==_k; _P=POS[_m]; _d,_i=_K0(_g.reshape(-1,3)).query(_P,workers=4); _r=_i//_g.shape[1]; _ZR[_m]=_mz[_r,0]-((_P-_g.reshape(-1,3)[_i])*_ax[_r]).sum(1)
for _pass in (0,1):
  for _k in range(3,7):
        _m=INS==_k; _ys=np.where(_m.any(1))[0]; _y0,_y1=_ys[0],_ys[-1]+1; _xl=gaussian_filter(_m[_y0:_y1].argmax(1).astype(float),6,mode='nearest'); _nx_=430; _wdt=gaussian_filter(_m[_y0:_y1].sum(1).astype(float),12,mode='nearest'); _GR=np.minimum(.13*_wdt,60)[:,None].astype(np.float32); _AN=np.minimum(.30*_wdt,140)[:,None].astype(np.float32); _Y,_X=np.mgrid[0:_y1-_y0,0:_nx_].astype(np.float32); _xa=(_X+_xl[:,None]).astype(np.float32)
        _hol=lambda A,x_,y_: cv2.remap(A[_y0:_y1].astype(np.float32),x_,y_,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        _S=_hol(L,_xa,_Y); _M=(_hol(_m.astype(np.float32),_xa,_Y)>0.9).astype(np.float32); _bl=lambda A,sx,sy: cv2.GaussianBlur(A,(0,0),sigmaX=sx,sigmaY=sy)
        _LP=_bl(_S*_M[...,None],4,48)/np.maximum(_bl(_M,4,48),1e-3)[...,None]; _hm=_hol(((NA_[...,2]==2)*(1-ss(0.056,0.092,NA_[...,0]))).astype(np.float32),_xa,_Y); _HP=(_S-_LP)*(_M*(1-_hm))[...,None]
        _de=14*np.log1p(np.exp((_GR-_X)/14)); _vs=0 if _k<5 else (26 if _k==5 else -20); _st=1.15 if _k<5 else 0.80; _HE=cv2.remap(_HP,_X*(1 if _k<5 else 1.12)+_de*1.0,_Y+_vs*(1-ss(_GR,_AN,_X))-_de*(0.85 if _k<5 else 0.70),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); _wb=ss(2,45,_de)[...,None]; _HE=_HE*(1-_wb)+_bl(_HE,3.5,3.5)*_wb   # links der Grenze: Falte schräg nach oben weiterführen
        _hb=np.where((_M>0).any(0),(_M.shape[0]-1-(_M>0)[::-1].argmax(0)),_M.shape[0]-1).astype(float); _hb=gaussian_filter(_hb,12,mode='nearest')[None]; _ob_=ss(18,130,np.maximum(_hb-_Y,0)).astype(np.float32); _HE=_HE*_ob_[...,None]*np.where(_HE>0,0.60,1.0); _au=1-ss(_GR,_AN,_X);   # Falten beginnen weich unter der Naht, Lichtkanten halb so stark
        _xr=np.clip(.36*_wdt,20,_nx_-20)   # Lesestelle: dort sind die Falten im Foto voll ausgebildet
        _sz=_ZR[_ys[0]+np.arange(_y1-_y0),np.clip((_xl+_xr).astype(int),0,W-1)]
        if _pass==0:
            _pp=np.stack([_HP[_a,int(_xr[_a])-9:int(_xr[_a])+10].mean(0) for _a in range(_y1-_y0)]); _o=np.argsort(_sz); _pv=np.stack([gaussian_filter(np.interp(_zg,_sz[_o],_pp[_o,_c],left=0,right=0),2.2) for _c in range(3)],1); _PR[_k]=_pv*((1-ss(.02,.09,_zg))*ss(_sz.min()+.03,_sz.min()+.06,_zg))[:,None]; print('Ärmelfalten',_k,np.percentile(_PR[_k][:,0],[2,50,98]).round(2)); continue
        _zz=_hol(_ZR,_xa,_Y); _tx=np.clip(_X/_xr[:,None],0,1); _CD[_k]=(_y0,_y1,_xl.copy(),_xr.copy())
        _fd=ss(8,_GR+18,_X); _ton=med+0.06; _N=_S*(1-_au[...,None])+(_ton+_st*_HE*_fd[...,None])*_au[...,None]
        _yy1,_xx1=np.where(_m[_y0:_y1]); _q=(_xx1-_xl[_yy1]).astype(np.float32); _se=_q<_nx_-2; _yy1,_xx1,_q=_yy1[_se],_xx1[_se],_q[_se]; _z=lambda A: np.stack([map_coordinates(A[...,c],[_yy1,np.maximum(_q,0)],order=1,mode='nearest') for c in range(3)],-1)
        L[_yy1+_y0,_xx1]=_z(_N);  _gr1,_an1=_GR[_yy1,0],_AN[_yy1,0]; AUS[_yy1+_y0,_xx1]=1-ss(_gr1,_an1,_q); _wn=1-ss(4,_gr1*0.6,_q); _alt=_ws[_yy1+_y0,_xx1]; _ws[_yy1+_y0,_xx1]=np.where(_q<_an1+30,_wn,_alt)
_ZP=_ZR[ix[0],ix[1]]; _IP=INS[ix[0],ix[1]]
def _falte(k):   # Falten über die Außennaht: stetig in u, auch im Rand der Abwicklung fortgesetzt
    y0,y1,xl,xr=_CD[k]; Y,X=np.where(_IP==k); r_=np.clip(Y-y0,0,y1-y0-1); t=np.clip((X-xl[r_])/xr[r_],-.5,1.); z=_ZP[Y,X]; v=k<5; u=(1-t) if v else (1+t); P0=_PR[3 if k in (3,5) else 4]; P1=_PR[k]; f_=lambda P_,z_: np.stack([np.interp(z_,_zg,P_[:,c_]) for c_ in range(3)],-1); a=(.011+.005*(1-ss(-.30,-.15,z)))*u+.003*np.sin(u*2.2+z*37); C_=f_(P0,z-a)
    if not v: q_=np.maximum(t,0)[:,None]; C_=C_*(1-q_)+f_(P1,z-.006*(1-t))*q_
    _CG[Y,X]=C_*((1-ss(.35,1.0,t))*(.80+.25*np.sin(u*2.6+z*83))*(1-.45*(1-ss(-.30,-.18,z))))[:,None]
for _k in range(3,7): _falte(_k)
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
_ar=np.arange(N.NS-1,len(N.X['rumpf_v'])); _AL=np.vstack([N.X['rumpf_'+w_][_ar,c_] for w_ in 'vh' for c_ in (0,-1)]); _da=np.full((H,W),9.,np.float32); _am0=(ins>0)&(ins<7); _da[_am0]=np.minimum(_KDT(_AL).query(PO[_am0],distance_upper_bound=0.09,workers=4)[0],9)
_n4=np.abs(NOR[ix[0],ix[1]])**4; _n4/=_n4.sum(-1,keepdims=True)+1e-9; _rm=lambda a_,b_: cv2.remap(_q,_spg((a_)*870),_spg((b_)*870),cv2.INTER_CUBIC); _ps=(_n4[...,1:2]*_rm(PO[...,0]+.52,.62-PO[...,2])+_n4[...,0:1]*_rm(PO[...,1]+.31,.6-PO[...,2])+_n4[...,2:3]*_rm(PO[...,0]+.47,PO[...,1]+.66))/np.sqrt((_n4**2).sum(-1,keepdims=True)); _ps=_ps+(_ps-cv2.GaussianBlur(_ps,(0,0),2.6))*.5; _wa=np.maximum(1-ss(.035,.075,_da),ss(.33,.36,PO[...,2])*(ins<7)*(ins>0))[...,None].astype(np.float32); probe=probe*(1-_wa)+_ps*_wa*(1-.35*_ob[...,None])   # Raglan: Stoffbild läuft ohne Bruch vom Rumpf in den Ärmel
w=np.maximum(w,((1-ss(0.011,0.020,_dn))*_nm)[...,None])   # neben dem Kragen: ausgefranste Fotokante durch Stoff und eigene Naht ersetzen
ww=(1-w)*(ins[...,None]>0)+1e-3; b=np.stack([cv2.GaussianBlur(L[...,c]*ww[...,0],(0,0),sigmaX=42,sigmaY=30)/cv2.GaussianBlur(ww[...,0],(0,0),sigmaX=42,sigmaY=30) for c in range(3)],-1)
b=b*(1-AUS[...,None])+(med+0.06/0.55)*AUS[...,None]; _bz=np.where(ins>=3,.95,.55)[...,None]; ziel=b*_bz+med*(1-_bz)+probe
d,sl=NA_[...,0],NA_[...,1]; g_=lambda m,s_: np.exp(-0.5*((d-m)/s_)**2); das=0.55+0.45*np.sin(sl*2*np.pi/0.0042)
typ=NA_[...,2]
T2=TEX2[ix[0],ix[1]]; B2=BAND[ix[0],ix[1]][...,None]; dt=DT[ix[0],ix[1]]
n3=-0.42*np.exp(-0.5*(dt/0.0012)**2)+0.08*np.exp(-0.5*((dt-0.0042)/0.0015)**2)      # Schulternaht
ziel=ziel+((-0.42*np.exp(-0.5*((_dn-0.0004)/0.0009)**2)+0.10*np.exp(-0.5*((_dn-0.0026)/0.0010)**2)-0.50*das*np.exp(-0.5*((_dn-0.0046)/0.0007)**2)+0.08*np.exp(-0.5*((_dn-0.0062)/0.0011)**2))*_nm)[...,None]
r1_=np.where(ins<3,R1[ix[0],ix[1]],9.); ziel=ziel+(-0.26*np.exp(-0.5*(r1_/0.0011)**2)+0.10*np.exp(-0.5*((r1_-0.0036)/0.0014)**2))[...,None]*((ins<3)&(~ARMZ))[...,None]      # Seitennaht
t2l=np.stack([cv2.GaussianBlur(T2[...,c],(0,0),30) for c in range(3)],-1); T2=T2-0.5*(t2l-med)*(np.abs(t2l-med)<3); 
# Säume: Farbverlauf quer zum Saum aus dem ungestreckten Foto, darüber Stoffbild ohne Spiegelung und eigene Stiche
SAUMP={}
for typ_isl in (1,2,3,4,5,6):
    q_=(ins==typ_isl)&(typ==2)&(d<0.075); fr=q_&(w[...,0]<0.12)
    if fr.sum()<500: fr=q_
    k_=np.clip((d/0.00075).astype(int),0,99); cnt=np.bincount(k_[fr],minlength=100)+1e-6; pf=np.stack([np.bincount(k_[fr],weights=L[...,c][fr],minlength=100)/cnt for c in range(3)],1); ok_=cnt>20; pf=np.stack([np.interp(np.arange(100),np.where(ok_)[0],pf[ok_,c]) for c in range(3)],1); gl=np.stack([np.convolve(np.pad(pf[:,c],12,mode='edge'),np.ones(25)/25,mode='valid') for c in range(3)],1)
    SAUMP[typ_isl]=np.clip((pf-gl).mean(1,keepdims=True)*np.where((pf-gl).mean(1,keepdims=True)>0,np.ones(3),np.ones(3)),-0.5,0.5)*(0.85 if typ_isl>2 else 1); st_=SAUMP[{5:3,6:4}.get(typ_isl,typ_isl)][k_[q_]] if typ_isl>2 else (pf-gl)[k_[q_]]; hell=0*st_.mean(1); ziel[q_]+= 1.7*(st_+hell[:,None])*(1-ss(0.060,0.074,d[q_]))[:,None]
ziel=ziel+KN[...,None]
# Saumband: hinten ganz gezeichnet, vorn nur ein schmaler Übergang zwischen Foto und Zeichnung, damit die Naht nirgends abreißt
_hb=((typ==2)*np.where(ins>=3,1-ss(0.046,0.080,d),1-ss(0.050,0.066,d)))[...,None]; _wh=np.where((ins==2)|(ins==5)|(ins==6),1.0,np.where((ins==3)|(ins==4),1.0,w[...,0]))[...,None]; w=w*(1-_hb)+_wh*_hb
w=np.where((ins==7)[...,None],0,w); L=L+np.where(ins==7,KN[ix[0],ix[1]],0)[...,None]   # Kragen rundum aus einem Guss, kein Stoffstück an den Schultern
L=L*(1-w)+ziel*w; dh=np.where(NA_[...,2]==2,NA_[...,0],9.); pass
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
_am=(typ==1)&(ins<3); _sp=np.clip(0.9+0.32*up(rau(4,31)),0.45,1.15); _da=0.35+0.65*(np.sin(sl*2*np.pi/0.0040)>-0.3); _hl=np.maximum(L.mean(-1)-(med.mean()+0.45),0)*_am*(1-ss(0.010,0.018,d))*0; L=L-0.7*_hl[...,None]; L=L+(( -0.34*g_(0.0,0.0011)+0.16*g_(0.0034,0.0018)*_sp)*_am*0)[...,None]
_v=ss(0.24,0.32,PO[...,2])*(ins<3)*(1-(_dk<0.05)); _lm=L.mean(-1).astype(np.float32); _bp=cv2.GaussianBlur(_lm,(0,0),10)-cv2.GaussianBlur(_lm,(0,0),70); L=L-(0.55*np.maximum(_bp-0.03,0)*_v+0.65*np.minimum(_bp+0.03,0)*_v)[...,None]   # Schulter: keine Glanzflecken
_ub=((1-ss(0.355,0.390,PO[...,2]))*ss(0.28,0.31,PO[...,2])).astype(np.float32); _vs=(ss(0.20,0.27,PO[...,2])*(ins==1)*ss(0.09,0.13,np.abs(PO[...,0]))*(1-ss(0.0,1.0,w[...,0]))).astype(np.float32); _lm=L.mean(-1).astype(np.float32); _g4=cv2.GaussianBlur(_lm,(0,0),4); _g14=cv2.GaussianBlur(_lm,(0,0),14); _g60=cv2.GaussianBlur(_lm,(0,0),60); L=L-(_vs*(0.90*(_g4-_g14)+(0.55+0.40*_ub)*np.minimum(_g14-_g60,0)))[...,None]   # Schulterflecken: halber Kontrast, Ränder weich
_sa=(ins>=3)&(ins<7); _bp=cv2.GaussianBlur(_lm,(0,0),5)-cv2.GaussianBlur(_lm,(0,0),60); L=L-(0.40*np.maximum(_bp-0.06,0)*_sa)[...,None]
_hz=PO[...,2][(ins==2)&(typ==2)&(d<0.004)].mean(); _hu=PO[...,2]-_hz; _sei=(ins<3)*np.maximum((ins==2)*1.0,ss(0.17,0.215,np.abs(PO[...,0]))); _lm=L.mean(-1).astype(np.float32); _bp=cv2.GaussianBlur(_lm,(0,0),5)-cv2.GaussianBlur(_lm,(0,0),75); L=L-(0.75*_bp*_sei*(1-ss(0.035,0.115,_hu)))[...,None]   # Falten laufen über dem Saum weich aus
_pf=SAUMP[1].mean(1); _hs=(12+int(np.argmin(_pf[12:75])))*0.00075; print('Saumnaht mm',round(_hs*1e3,1)); _ns=0.75+0.25*np.sin(sl*2*np.pi/0.0036); _hn=(-0.20*g_(_hs,0.0011)*_ns+0.10*g_(_hs-0.0036,0.0016)-0.13*g_(_hs-0.0068,0.0010)*_ns+0.05*g_(_hs+0.0045,0.0022))*(typ==2)*(ins<3)*np.where(ins==2,1.0,np.maximum(w[...,0],ss(0.10,0.17,np.abs(PO[...,0])))); L=L+.45*_hn[...,None]+(.16*g_(_hs+.0004,.0016)*(typ==2)*(ins<3))[...,None]   # Doppelnaht am Saum rundum
L=L+(0.30*np.exp(-0.5*(np.maximum(d,0)/0.0016)**2)*(typ==2))[...,None]   # Stoffkante am Saum fängt etwas Licht
_ax=np.abs(NOR[ix[0],ix[1]][...,0]); _sr2=((ins<3)*np.where(ins==2,ss(0.80,0.99,_ax)*.5,ss(0.85,1.0,_ax)*.4)*(1-ss(0.10,0.20,PO[...,2]))).astype(np.float32); _yw=-PO[...,1]+0.016*np.sin(PO[...,2]*41+0.6)+0.010*np.sin(PO[...,2]*83+2); _sr2=np.maximum(_sr2,.30*((ins==1)*(1-ss(0.010,0.050,_yw))*(1-ss(0.10,0.20,PO[...,2]))).astype(np.float32)); _sr2=cv2.GaussianBlur(_sr2,(0,0),22)*(ins<3)*(1-(typ==2)*(1-ss(0.034,0.046,d)))
_lm=L.mean(-1).astype(np.float32); _msk=(ins>0).astype(np.float32); _bl2=lambda a_,s_: cv2.GaussianBlur(a_,(0,0),s_); _br=_bl2(_lm,5)-_bl2(_lm,95); L=L-(0.80*_br*_sr2)[...,None]   # Seite: abgebrochene Fotofalten raus, ruhiger Stoff
_lm=L.mean(-1).astype(np.float32); _bp=_bl2(_lm,3.0)-_bl2(_lm,24); _bk=np.sign(_bp)*np.maximum(np.abs(_bp)-np.where(ins==1,0.075-0.050*(1-ss(-0.10,0.05,PO[...,2])),0.075),0); L=L+((_bk-_bp)*(ins<7)*(typ==0)*(_dn>0.012)*(R1[ix[0],ix[1]]>0.006))[...,None]   # Wolken unter 0,075 weg, echte Falten bleiben
_w=lambda p_,l_: 0.35+0.65*ss(-0.35,0.35,np.sin(sl*2*np.pi/l_+p_)); _am2=(typ==2)*(ins>=3)*(ins<7)
L=L+((-0.22*g_(0.0215,0.0008)*_w(0,0.0034)+0.24*g_(0.0245,0.0015)-0.20*g_(0.0276,0.0007)*_w(1.7,0.0030)+0.06*g_(0.0290,0.0010))*_am2)[...,None]
_hn2=(-0.34*g_(_hs,0.0008)*_w(0,0.0034)+0.14*g_(_hs-0.0032,0.0013)-0.26*g_(_hs-0.0064,0.0007)*_w(1.2,0.0032))*(typ==2)*(ins<3); L=L+.45*_hn2[...,None]
_kr=rng.normal(0,1,(H,W)).astype(np.float32); _wb1=cv2.GaussianBlur(_kr,(0,0),sigmaX=2.6,sigmaY=0.75); _wb1/=_wb1.std(); _wb2=cv2.GaussianBlur(np.roll(_kr,333,1),(0,0),sigmaX=0.8,sigmaY=2.0); _wb2/=_wb2.std()   # gestrickter Stoff: feine Maschenreihen
korn=(E('TEE_KORN',0.022)*_wb1+E('TEE_KORN',0.022)*0.75*_wb2)*np.where(ins==7,0.4,1)+0.018*f1+0.008*f2+0.002*f3; _lm=L.mean(-1).astype(np.float32); L=L+(0.35*(_bl2(_lm,3.5)-_bl2(_lm,60))*(ins==1)*(1-_sr2)*(1-ss(-0.12,0.0,PO[...,2]))*(typ==0))[...,None]; _lm=L.mean(-1).astype(np.float32); _m4=np.isin(ins,(1,3,4))*(typ==0)*(_dn>0.02)*(1-_sr2)*np.where(ins==1,ss(-0.12,0.0,PO[...,2]),1.0); L=L+(0.30*(_bl2(_lm,5)-_bl2(_lm,65))*_bl2(_m4.astype(np.float32),8)*(ins<7))[...,None]; L=L+korn[...,None]   # Falten an Brust, Ärmeln und Bauchfalten vorn so deutlich wie im Foto
# Faltenbild des Fotos eins zu eins: mittlere Größen (1,5 bis 22 Fotopixel) kommen direkt aus dem Foto, zur Seite hin weich auslaufend
PHX=PHX[ix[0],ix[1]]; _pf=PH['front'].mean(-1).astype(np.float32); _ai=cv2.resize(cv2.erode((np.array(Image.open('front_rgba.png').split()[-1])>127).astype(np.uint8),cv2.getStructuringElement(2,(23,23))),None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST)>0; _xx2=np.arange(_pf.shape[1])[None]/2.; _yy2=np.arange(_pf.shape[0])[:,None]/2.; _ai=_ai|((_yy2<430)&(_yy2>150)&(_xx2>250)&(_xx2<815)); _ii2=edt(~_ai,return_distances=False,return_indices=True); _pf=cv2.GaussianBlur(_pf[_ii2[0],_ii2[1]],(0,0),1.5)*(~_ai)+_pf*_ai   # Fotorand (Freistellkante) nach innen ersetzt
_G=lambda s_: cv2.GaussianBlur(_pf,(0,0),s_); _fe=np.clip(_G(2.6)-_G(17),-1.4,.75); _gb=np.clip(_G(17)-_G(40),-.9,.6); _en=np.sqrt(cv2.GaussianBlur((_G(4)-_G(17))**2,(0,0),20)); _ms=cv2.GaussianBlur(ss(E('TEE_E0',.008),E('TEE_E1',.032),_en).astype(np.float32),(0,0),8); print('Faltenenergie',np.percentile(_en[_ai],[10,30,50,70,90]).round(3)); _fe=np.where(_fe>0,_fe*E('TEE_BH2',.90),_fe*E('TEE_BD2',1.08))*_ms; cv2.imwrite('ms.png',(_ms*255).astype(np.uint8)); _bp=_fe+_gb*(1.05+.35*_ms); _yk=_yy2-(126*2.4+66); _xk=np.minimum(np.abs(_xx2-(70*2.4+140)),np.abs(_xx2-(256*2.4+140))); _bp=np.where(_bp>0,_bp*(1-.5*(1-ss(30,75,_xk))*ss(-5,15,_yk)*(1-ss(80,130,_yk))),_bp); _bp=_bp.astype(np.float32)   # Lichtflecken unter der Achsel gedämpft
_bp=cv2.remap(_bp,PHX[...,0].astype(np.float32)*2+.5,PHX[...,1].astype(np.float32)*2+.5,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
_bp=_bp+(cv2.GaussianBlur(probe.mean(-1).astype(np.float32),(0,0),2.6)-cv2.GaussianBlur(probe.mean(-1).astype(np.float32),(0,0),20))*1.0   # Flecken des kleinen Fotos weg, Stoffkorn bleibt
_lm=L.mean(-1).astype(np.float32); _bl_=cv2.GaussianBlur(_lm,(0,0),2.6)-cv2.GaussianBlur(_lm,(0,0),43); _mp_=(np.isin(ins,(1,3,4))*(1-ss(5.0,12.0,st))*np.where(typ==2,ss(.030,.045,d),1)*ss(.012,.022,_dn)*np.where(ins==1,1,1-ss(.25,.8,AUS))*np.where(ins==1,ss(.002,.040,np.where(ARMZ,9,R1[ix[0],ix[1]])),1)).astype(np.float32); _mp_=cv2.GaussianBlur(_mp_,(0,0),9)*np.isin(ins,(1,3,4)); L=L+(_mp_*(_bp-_bl_))[...,None]; print('Foto-Falten auf',round(float((_mp_[ins==1]>.5).mean()),2),'vom Vorderteil')
# Falten laufen um die Seite: Höhenprofil der Falten vorn und hinten, 60 bis 85 mm neben der Naht abgelesen, wird über die Seitennaht weitergeführt und dabei schwächer
_lm=L.mean(-1).astype(np.float32); _bs=cv2.GaussianBlur(_lm,(0,0),4)-cv2.GaussianBlur(_lm,(0,0),46); _r1=np.where(ARMZ,9,R1[ix[0],ix[1]]); _zq=PO[...,2]+.004*np.sin(PO[...,1]*70+np.sign(PO[...,0])); _zb=np.arange(-.45,.25,.0015); _neu=np.zeros((H,W),np.float32); _mw=np.zeros((H,W),np.float32)
for _sg in (-1,1):
    _pr={}; _nk={}; _S0=np.full((H,W),.078,np.float32)   # Ablesestelle: dort sind die Falten noch voll ausgeprägt
    for _k,_s0 in ((1,.073),(2,.062)):
        _m=(INS==_k)&(np.sign(PO[...,0])==_sg)&(typ==0); _pp=[]
        for _s1 in (_s0,_s0+.012):
            _q2=_m&(np.abs(_r1-(_S0+_s1-_s0 if _k==1 else _s1))<.0035); _i=np.clip(((PO[...,2][_q2]+.45)/.0015).astype(int),0,len(_zb)-1); _c=np.bincount(_i,minlength=len(_zb)); _pp.append(gaussian_filter(np.where(_c>3,np.bincount(_i,weights=_bs[_q2],minlength=len(_zb))/np.maximum(_c,1),0),1.0))
        _pr[_k]=_pp[0]*[0,1.25,1.1][_k]; _sch_=np.arange(-8,9); _ko=np.array([gaussian_filter(-(np.roll(_pp[1],-v_)-_pp[0])**2,9)-2e-5*abs(v_) for v_ in _sch_]); _nk[_k]=gaussian_filter(_sch_[_ko.argmax(0)]*.0015/.012,9); print('Seitenfalten Neigung',_sg,_k,np.percentile(_nk[_k],[5,50,95]).round(2))   # Neigung: Höhenänderung je Meter nach innen
    for _k in (1,2):
        _m=(INS==_k)&(np.sign(PO[...,0])==_sg)&(_r1<.135); _s=_r1[_m]*(-1 if _k==1 else 1)
        def _g(k_,w_):   # w_ = Weg ab der Ablesestelle; Neigung klingt über 60 mm ab
            w_=np.maximum(w_,0); e_=.060*(1-np.exp(-w_/.060)); z_=PO[...,2][_m]; n_=np.interp(z_,_zb,_nk[k_]); z0=z_+n_*e_; z0=z_+np.interp(z0,_zb,_nk[k_])*e_; return np.interp(z0,_zb,_pr[k_])
        _wf=1-ss(-.085,.075,_s); _wh2=ss(-.045,.045,_s); _neu[_m]=_g(1,_s+_S0[_m])*_wf+_g(2,.062-_s)*_wh2; _mw[_m]=1-(ss(_S0[_m]-.024,_S0[_m],_r1[_m]) if _k==1 else ss(.044,.062,_r1[_m]))
_mw=cv2.GaussianBlur(_mw*(typ==0)*(1-ss(.07,.13,PO[...,2])).astype(np.float32),(0,0),6)*(ins<3)*ss(.003,.007,_r1); L=L+(_mw*(_neu-_bs))[...,None]
# Nähte ohne Farbsprung: gleiche Helligkeit beiderseits von Armloch, Schulter, Seite und Ärmelnaht
_kan=[]
for _w in 'vh':
    for _sd,_c in (('L',0),('R',-1)): _kan.append(((_w=='h')+1,N.UVN['rumpf_'+_w][_ar[::-1],_c],3+'LR'.index(_sd)+2*(_w=='h'),N.UVN['arm_'+_w+_sd][0],N.X['arm_'+_w+_sd][0]))
_eq=np.linalg.norm(N.X['rumpf_v'][-1]-N.X['rumpf_h'][-1],axis=1)<1e-4; _kan.append((1,N.UVN['rumpf_v'][-1][_eq],2,N.UVN['rumpf_h'][-1][_eq],N.X['rumpf_v'][-1][_eq]))
for _c in (0,-1): _kan.append((1,N.UVN['rumpf_v'][:N.NS,_c],2,N.UVN['rumpf_h'][:N.NS,_c],N.X['rumpf_v'][:N.NS,_c]))
for _i,_sd in enumerate('LR'):
    for _c in (0,-1): _kan.append((3+_i,N.UVN['arm_v'+_sd][:,_c],5+_i,N.UVN['arm_h'+_sd][:,_c],N.X['arm_v'+_sd][:,_c]))
def _dicht(a_,n_=5): return np.vstack([a_[:-1]*(1-f_)+a_[1:]*f_ for f_ in np.linspace(0,1,n_,endpoint=False)]+[a_[-1:]])
for _run in range(4):
    _lm=L.mean(-1).astype(np.float32); _sp_=[]; _LK={}
    for _k in range(1,7):
        _m=(ins==_k)&(INS>0); _g=cv2.GaussianBlur(_m.astype(np.float32),(0,0),9); _LK[_k]=cv2.GaussianBlur(_lm*_m,(0,0),9)/np.maximum(_g,1e-4)
    _pt={k:[] for k in range(1,7)}; _dv={k:[] for k in range(1,7)}
    for _a,_ua,_b,_ub,_xa in _kan:
        _ua,_ub,_xa=_dicht(_ua),_dicht(_ub),_dicht(_xa); _gt=lambda k_,u_: map_coordinates(_LK[k_],[u_[:,1]*H-.5,u_[:,0]*W-.5],order=1,mode='nearest'); _de=_gt(_a,_ua)-_gt(_b,_ub); _sp_.append(np.abs(_de).mean()); _pt[_a].append(_xa); _dv[_a].append(-_de/2); _pt[_b].append(_xa); _dv[_b].append(_de/2)
    print('Sprung an den Nähten',np.round(_sp_,3))
    for _k in range(1,7):
        _m=(ins==_k)&(INS>0); _P=np.vstack(_pt[_k]); _D=np.concatenate(_dv[_k]); _dd,_ii=_KDT(_P).query(PO[_m],k=16,distance_upper_bound=.09,workers=4); _ok=np.isfinite(_dd); _g=np.where(_ok,np.exp(-.5*((np.where(_ok,_dd,9)-np.where(_ok,_dd,9)[:,:1])/.004)**2),0)*_ok; _v=(_g*_D[np.minimum(_ii,len(_D)-1)]).sum(1)/np.maximum(_g.sum(1),1e-6); _z=np.zeros((H,W),np.float32); _z[_m]=_v*(1-ss(0,.075,np.where(_ok[:,0],_dd[:,0],9))); _g=cv2.GaussianBlur(_m.astype(np.float32),(0,0),5); L=L+((cv2.GaussianBlur(_z,(0,0),5)/np.maximum(_g,1e-4))*_m)[...,None]
L=L[ix[0],ix[1]]
# Raglannähte: vorn auf die Linie im Foto eingerastet, hinten gleiche Linie bis zur hinteren Halsnaht
_mp=open('masse.py').read(); _px=lambda P: np.array(P,float)*2.4+[139.5,65.5]; _cc=2*(328./2*2.4+139.5); RAG={}; exec(_mp[_mp.index('RAG=dict('):].replace('Zf(','_px('))
def _fein(P,n=500): from scipy.interpolate import PchipInterpolator as PC_; t_=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; return PC_(t_,P)(np.linspace(0,t_[-1],n))
_fl=np.log(np.maximum(np.array(Image.open('front_leer.png').convert('L')).astype(np.float32),2)); _fb=cv2.GaussianBlur(_fl,(0,0),1.2)-cv2.GaussianBlur(_fl,(0,0),6)
def _rast(P):
    q=_fein(P); t_=np.gradient(q,axis=0); t_/=np.linalg.norm(t_,axis=1,keepdims=True); n_=np.c_[-t_[:,1],t_[:,0]]; o_=np.arange(-6,6.1,.5); v_=np.array([map_coordinates(_fb,[q[:,1]+n_[:,1]*a_,q[:,0]+n_[:,0]*a_],order=1) for a_ in o_])-0.0012*o_[:,None]**2; v_=gaussian_filter(v_,(0,14)); k_=gaussian_filter(o_[v_.argmax(0)],18); k_*=np.clip(np.minimum(np.arange(500),499-np.arange(500))/40.,0,1); print('Raglan Versatz px',np.abs(k_).max().round(1)); return q+n_*k_[:,None]
_hint=[(121.5,13.5),(112,21),(103,30),(95,39),(87,47),(79.5,55.5),(73,65),(68.5,75),(65.6,86),(64.5,97),(64.6,108),(66.2,117),(68.3,126)]; _hl_,_hr_=_fein(_px(_hint)),_fein(_px([(328-a_,b_) for a_,b_ in _hint[:-1]]+[(258,125)]))
_vo=np.isin(ins,(1,3,4)); _hi=np.isin(ins,(2,5,6)); _dr=np.full((H,W),9.,np.float32); _lr=np.zeros((H,W),np.float32)
for _m,_ks in ((_vo,(_rast(RAG['L']),_rast(RAG['R']))),(_hi,(_hl_*[-1,1]+[_cc,0],_hr_*[-1,1]+[_cc,0]))):
    _q=np.vstack(_ks); d_,i_=_KDT(_q).query(PHX[_m],distance_upper_bound=30,workers=4); _dr[_m]=np.minimum(d_,30)/870; _s=np.r_[0,np.cumsum(np.hypot(*np.diff(_q,axis=0).T))]/870; _lr[_m]=_s[np.minimum(i_,len(_q)-1)]
_gr=lambda m_,s_: np.exp(-0.5*((_dr-m_)/s_)**2); _st=0.6+0.4*ss(-.3,.3,np.sin(_lr*2*np.pi/.0030)); _wr=np.where(_vo,1.05,1.25)*(ins<7)*(1+.9*ss(.45,.85,np.abs(NOR[ix[0],ix[1]][...,0])))*ss(.010,.032,np.min([np.linalg.norm(PO-a_,axis=-1) for a_ in N.X['rumpf_v'][N.NS-1,[0,-1]]],0))
L=L+((0.20*_gr(0,.0010)-0.20*_gr(.0026,.0008)*_st+0.05*_gr(.0044,.0012))*_wr)[...,None]; print('Raglan gezeichnet',int((_dr<.002).sum()))
_sh=(1-ss(.0,.030,np.where(ins<3,np.minimum(R1[ix[0],ix[1]],9),9)))*(1-ss(.133,.148,PO[...,2]))*ss(.0,.09,PO[...,2])*(ins<3); L=L-(1.5*cv2.GaussianBlur(_sh.astype(np.float32),(0,0),6))[...,None]; _ak=np.vstack([N.X['rumpf_v'][N.NS-1,[0,-1]]]); _dk2=np.min([np.linalg.norm((PO-a_)*[1,.55,.8],axis=-1) for a_ in _ak],0); _arm=(ins>=3)&(ins<7); _un=np.vstack([N.X['arm_v'+s_][:,min((0,-1),key=lambda q_: abs(N.X['arm_v'+s_][-1,q_,0]))] for s_ in 'LR']); _du=np.full((H,W),.2,np.float32); _du[_arm]=np.minimum(_KDT(_un).query(PO[_arm],workers=4)[0],.2); _in=(.9*np.exp(-.5*(_du/.0075)**2)+.62*np.exp(-.5*(_du/.021)**2))*_arm*(.12+.88*ss(-.13,.05,PO[...,2])); L=L-((3.6*np.exp(-.5*(_dk2/.0105)**2)+.9*np.exp(-.5*(_dk2/.028)**2))*(ins<7)+1.15*cv2.GaussianBlur(_in.astype(np.float32),(0,0),6))[...,None]   # Schatten zwischen Ärmel und Rumpf
LG=json.load(open('lage.json')); WE=lambda l: LG['weiss']*np.exp((l-np.log(60.))/LG['G'])   # Kontrastverstärkung zurücknehmen: weißer Stoff
# Achsel: graue Fläche (im Rohbild unten abgeschnitten) aufhellen, dafür die Berührungslinie Arm/Rumpf schmal und tief
_md=float(np.median(L[(ins==1)])); _sm_=_md-L.mean(-1); _gr=E('TEE_AP',1.2); _nah=(PO[...,2]>.02)*(PO[...,2]<.32)*(ins>0)*(ins<7); _neu=np.where(_sm_>_gr,_gr+(_sm_-_gr)*.30,_sm_); _dl=((_sm_-_neu)*_nah).astype(np.float32); _wk=cv2.GaussianBlur((_dl>.02).astype(np.float32),(0,0),6); L=L+_dl[...,None]; L=L*(1-_wk[...,None])+cv2.GaussianBlur(L.astype(np.float32),(0,0),5)*_wk[...,None]
_gp=np.full((H,W),9.,np.float32)
for _s,_j in (('L',(3,5)),('R',(4,6))):
    _A=np.vstack([N.X['arm_v'+_s].reshape(-1,3),N.X['arm_h'+_s].reshape(-1,3)]); _R=np.vstack([N.X['rumpf_v'][:N.NS].reshape(-1,3),N.X['rumpf_h'][:N.NS].reshape(-1,3)]); _R=_R[_R[:,0]*(-1 if _s=='L' else 1)>.1]; _az=N.X['rumpf_v'][N.NS-1,0 if _s=='L' else -1]
    for _w,_Q in ((np.isin(ins,_j),_R),((ins<3)&(ins>0)&(PO[...,0]*(-1 if _s=='L' else 1)>.1),_A)):
        _w=_w&(PO[...,2]>.03)&(PO[...,2]<_az[2]+.004); _gp[_w]=np.minimum(_gp[_w],_KDT(_Q).query(PO[_w],distance_upper_bound=.05,workers=4)[0]+np.maximum(PO[_w][:,2]-_az[2]+.018,0)*.5)
    _w=(ins>0)&(ins<7); _e=np.linalg.norm(PO-_az,axis=-1); _gp=np.where(_w,np.minimum(_gp,_da*1.3+np.maximum(_e-.012,0)*.35),_gp)
_ak=np.exp(-(_gp/E('TEE_AW',.0040))**1.2)*ss(.055,.085,PO[...,2]); _ak=cv2.GaussianBlur(_ak.astype(np.float32),(0,0),3.0); L=L-(E('TEE_AK',9.0)*_ak)[...,None]
L=L+E('TEE_UM',1.)*_CG; _nz=NOR[ix[0],ix[1]][...,2]; L=L-(E('TEE_OB',.20)*ss(-.1,.5,_nz)*(ins<7)*(ins>0))[...,None]   # Schulter und obere Brust: das Licht des Modells kommt schon von oben
L=L.astype(np.float32); C=WE(L); g=C.mean(-1,keepdims=True); C=g+(C-g)*E('TEE_SAT',0.9); 
C=srgb(np.clip(lin(np.clip(C,0,255))*HELL,0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('tex.png')
# Feine Normalen aus Korn und Nähten
L=L.astype(np.float32); hh=(L.mean(-1)-cv2.GaussianBlur(L.mean(-1),(0,0),5)); hh=np.clip(hh,-0.25,0.25)*1.0; gx=cv2.Sobel(hh,cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh,cv2.CV_32F,0,1)/8; k=E('TEE_NRM',1.3); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)[::-1]).save('normal.png')
i=WE(med)[None,None]*np.exp(0.012*f1[:1024,:1024,None]+0.008*f2[:1024,:1024,None])*E('TEE_IN',.60); _ui=np.arange(i.shape[1])/i.shape[1]; _ui=np.minimum(_ui,1-_ui)/1.6; i=i*(1.06-.34*ss(.02,.115,_ui))[None,:,None]; Image.fromarray(np.clip(i,0,255).astype(np.uint8)).save('innen.png')
_vA=np.linspace(1,0,1024)[:,None]; _fA=0.42+0.53*ss(0.45,1.0,_vA); _iA=i*_fA[...,None]; Image.fromarray(np.clip(_iA,0,255).astype(np.uint8)).save('innen_arm.png')   # oben im Bild = Saum, unten = Armloch
# Druck: Lage aus dem Foto
J=json.load(open('decal.json')); D={}
for k_,(g_s,dy_) in {'front':(0.985,0)}.items():   # Druck liegt näher an der Kamera als der Umriss: ohne Korrektur wirkt er 7 bis 8 % zu groß
    b_=J[k_]; mx,my=(b_['x0']+b_['x1'])/2,(b_['y0']+b_['y1'])/2; J[k_]={q:(mx if q[0]=='x' else my)+(b_[q]-(mx if q[0]=='x' else my))*g_s+(dy_ if q[0]=='y' else 0) for q in b_}
for s_,n in [q for q in (('v','front'),('h','back')) if q[1] in J]:
    b=J[n]; P=N.F[('rumpf_' if len(s_)==1 else 'arm_')+s_+'_Ph']; U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-0.01)&(U<1.01)&(V>-0.01)&(V<1.01); i,j=np.where(m); D['uv_'+s_]=np.dstack([U,V]); D['box_'+s_]=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])])
np.savez('druck.npz',**D)
