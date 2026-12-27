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
def foto(n):
    I=np.array(Image.open(n+'.png').convert('RGB')).astype(np.float32); a=np.array(Image.open(n+'_rgba.png').split()[-1])>127
    if n=='front':   # rechter Ärmel ist im Foto angeschnitten: Rest spiegeln
        c=1066; x=np.arange(1024); 
        for y in range(330,590):
            for q in range(886,960): 
                if 0<=c-q<1024: w=ss(884,896,q); I[y,q]=I[y,q]*(1-w)+I[y,c-q]*w; a[y,q]=a[y,c-q] if q>=895 else a[y,q]
    else:
        c=986
        for y in range(330,600):
            for q in range(100,168):
                w=1-ss(156,166,q); I[y,q]=I[y,q]*(1-w)+I[y,c-q]*w; a[y,q]=a[y,c-q] if q<137 else a[y,q]
    pm=cv2.dilate((np.load('printmask_'+n+'.npy')>0.35).astype(np.uint8),cv2.getStructuringElement(2,(11,11)))>0
    if n=='back': pm=cv2.morphologyEx(pm.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15)))>0; hf=np.zeros_like(a,np.uint8); yy,xx=np.where(pm&(np.arange(1024)[:,None]>290)&(np.arange(1024)[None]>245)&(np.arange(1024)[None]<668)); cv2.fillConvexPoly(hf,cv2.convexHull(np.c_[xx,yy].astype(np.int32)),1); pm|=hf>0
    good=cv2.erode(a.astype(np.uint8),cv2.getStructuringElement(2,(7,7)))>0; ix=edt(~good,return_distances=False,return_indices=True); I=I[ix[0],ix[1]]   # Rand: nach innen gelegene Pixel
    # Druckfläche: glatte Fortsetzung der Umgebung + Stoffkorn aus freier Fläche
    w=(~pm).astype(np.float32); lo=lambda A,q: np.stack([gaussian_filter(A[...,k]*w,q) for k in range(3)],-1)/np.maximum(gaussian_filter(w,q),1e-4)[...,None]
    F=I.copy(); L=None
    for q in (60,30,14,7): 
        G=lo(I,q); c=ss(0.02,0.25,gaussian_filter(w,q))[...,None]; L=G if L is None else L*(1-c)+G*c
    y0,x0=(330,440) if n=='front' else (600,440); P=I[y0:y0+140,x0:x0+110]; P=P-np.stack([gaussian_filter(P[...,k],10) for k in range(3)],-1); T=stoffkorn(P,1024,1024,5 if n=='front' else 6)
    m=gaussian_filter(pm.astype(np.float32),1.5)[...,None]; F=I*(1-m)+(L+T)*m
    return F,a,pm
# Rohbilder 2-fach vergrößert und leicht geschärft
def gross(F): G=cv2.resize(F,(2048,2048),interpolation=cv2.INTER_CUBIC); return np.clip(G+(G-cv2.GaussianBlur(G,(0,0),1.6))*0.32,0,255)
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
PH={}
for n in ('front','back'):
    F,a,pm=foto(n); l=lin(F); Y=l.mean(-1); aa=a.astype(np.float32); med=np.median(Y[a])
    g=gaussian_filter(Y*aa,38)/np.maximum(gaussian_filter(aa,38),1e-3)   # breite Lichtverteilung: teilweise herausrechnen, weil das Modell selbst beleuchtet wird
    k=(med/np.maximum(g,1e-4))**FLACH; k=np.clip(k,0.6,1.8); Y2=Y*k
    dk=ss(0.10,0.55,Y2/med); f=(k*(1+(1-dk)*0.9))[...,None]      # tiefe Fotoschatten anheben
    PH[n]=np.log(np.maximum(gross(srgb(np.clip(l*f,0,1))),1)); print(n,'Median lin %.4f'%med)
def raster(uv,vals):   # uv (n,m,2) 0..1, vals (n,m,k): Gitter in Texel (bilinear je Dreieck)
    n,m=uv.shape[:2]; out=np.zeros((H,W,vals.shape[-1]),np.float32); hit=np.zeros((H,W),bool); q=np.c_[uv[...,0].ravel()*W-0.5,uv[...,1].ravel()*H-0.5]; v=vals.reshape(-1,vals.shape[-1])
    i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    for t in T:
        p=q[t]; x0,y0=np.floor(p.min(0)-0.01).astype(int); x1,y1=np.ceil(p.max(0)+0.01).astype(int); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; k=(b>=-0.02)&(c>=-0.02)&(b+c<=1.02)&(X>=0)&(Y>=0)&(X<W)&(Y<H)
        if k.any(): B,C=b[k][:,None],c[k][:,None]; out[Y[k],X[k]]=v[t[0]]*(1-B-C)+v[t[1]]*B+v[t[2]]*C; hit[Y[k],X[k]]=True
    return out,hit
TEX=np.full((H,W,3),np.nan,np.float32); INS=np.zeros((H,W),np.int8); POS=np.zeros((H,W,3),np.float32); STR=np.ones((H,W),np.float32); TEX2=np.zeros((H,W,3),np.float32); BAND=np.zeros((H,W),np.float32); R1=np.full((H,W),9.,np.float32); SEITE=np.zeros((H,W),np.float32); DT=np.full((H,W),9.,np.float32); MET=np.zeros((H,W,2),np.float32); NAHT=np.zeros((H,W,3),np.float32); NAHT[...,0]=1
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
    o,h=raster(N.UVN[t],np.dstack([Ph,X,dx,dA,dH,zeile,lang,P2,wb,dT,np.minimum(lang,lang[:,-1:]-lang)])); SEITE[h]=(1-ss(0.07,0.15,np.minimum(o[h][:,9],1e3) if not t.startswith('rumpf') else o[h][:,14])); R1[h]=np.where(np.abs(o[h][:,8])<9,o[h][:,14],9.) if t.startswith('rumpf') else 9.; BAND[h]=o[h][:,12]; DT[h]=o[h][:,13]; MET[h]=np.c_[o[h][:,9],o[h][:,8]] if 0 else MET[h]
    TEX2[h]=np.stack([map_coordinates(PH[n][...,c],[o[h][:,11]*2+0.5,o[h][:,10]*2+0.5],order=1,mode='nearest') for c in range(3)],-1); dA_,dH_=o[h][:,6],o[h][:,7]; ty=np.where(dA_<0.012,1,np.where(dH_<0.045,2,0)); NAHT[h]=np.c_[np.where(ty==1,dA_,dH_),np.where(ty==1,o[h][:,8],o[h][:,9]),ty]; s=np.stack([map_coordinates(PH[n][...,c],[o[h][:,1]*2+0.5,o[h][:,0]*2+0.5],order=1,mode='nearest') for c in range(3)],-1); TEX[h]=s; INS[h]=k+1; POS[h]=o[h][:,2:5]; STR[h]=o[h][:,5]
kr=N.KR; kp=N.F['kragen_ph']; nk,mk=kr.shape[:2]; kp=kp.copy(); sl0=N._l
for a0,a1,vz in ((0,N.nf-1,0),(N.nf-1,nk,1)):
    idx=np.arange(a0,a1+1)%nk; q_=sl0[a0:a1+1]-sl0[a0]; Lg=q_[-1]; g=0.085 if vz==0 else 0.075; a_=np.where(q_<g,2*g-q_,np.where(q_>Lg-g,2*(Lg-g)-q_,q_)); alt=kp[idx].copy()
    if vz==1: alt[0]=alt[1]; alt[-1]=alt[-2]
    neu_=np.stack([[np.interp(a_,q_,alt[:,m_,k_]) for k_ in range(2)] for m_ in range(mk)],0).transpose(2,0,1); W_=idx if vz==0 else idx[1:-1]; kp[W_,:,:2]=neu_ if vz==0 else neu_[1:-1]
kp2=np.concatenate([kp,kp[:1]]); fl=kp2[...,2:3]; kr2=np.concatenate([kr,kr[:1]]); prof=N.F['prof'][:,0]; pj=np.broadcast_to(np.arange(mk)[None,:,None],(nk+1,mk,1)); si=np.broadcast_to(N._l[:,None,None],(nk+1,mk,1))
_a=np.arange(nk+1); _j=np.minimum(np.minimum(_a,nk-_a),np.abs(_a-(N.nf-1))); _e=np.minimum(np.minimum(N._l,N._l[-1]-N._l),np.abs(N._l-N._l[N.nf-1])); kw1=1-ss(0.045,0.085,_e)   # Stoß vorn/hinten am Kragen
o,h=raster(N.KUV,np.dstack([kp2[...,:2],fl,pj,si,np.broadcast_to(prof[None,:,None],(nk+1,mk,1)),np.broadcast_to(kw1[:,None,None],(nk+1,mk,1))])); q=o[h]
s=np.zeros((h.sum(),3),np.float32); vorn=1-ss(0.02,0.98,q[:,2]); 
for n,w in (('front',vorn),('back',1-vorn)):
    s+=w[:,None]*np.stack([map_coordinates(PH[n][...,c],[q[:,1]*2+0.5,q[:,0]*2+0.5],order=1,mode='nearest') for c in range(3)],-1)
base=np.log(np.maximum(np.median(np.exp(TEX[INS==1]),0),1)); innen=ss(9.3,10.6,q[:,3]); rip=0.05*np.sin(q[:,4]*2*np.pi/0.0021)
s=s*(1-innen[:,None])+(base+0.16)*innen[:,None]+(rip*(0.35+0.65*innen))[:,None]; TEX[h]=s; INS[h]=7; sl_=q[:,4]; NAHT[h]=0
kn=0.75*(0.55+0.45*np.sin(sl_*2*np.pi/0.0044))*np.exp(-0.5*((q[:,5]-0.075)/0.036)**2)-0.45*np.exp(-0.5*((q[:,5]-0.0)/0.028)**2)-0.18*np.exp(-0.5*((q[:,5]-0.17)/0.04)**2); KN=np.zeros((H,W),np.float32); KN[h]=kn

# Randbereiche: dort ist das Foto gestreckt -> echte Stoffprobe in richtigem Maßstab, Nähte an ihrer Lage nachgezogen
ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); L=TEX[ix[0],ix[1]]; st=STR[ix[0],ix[1]]; ins=INS[ix[0],ix[1]]; NA_=NAHT[ix[0],ix[1]]
med=np.median(L[INS==1],0)
w=ss(1.35,2.1,st)*(ins<7); lo0=cv2.GaussianBlur(L.mean(-1).astype(np.float32),(0,0),9); rn=SEITE[ix[0],ix[1]]; w=np.maximum(w,ss(0.28,0.6,med.mean()-lo0)*rn*(ins<3)); w=np.maximum(w,(1-ss(0.035,0.065,R1[ix[0],ix[1]]))*(ins<3)); w=cv2.GaussianBlur(np.maximum(w,cv2.GaussianBlur(w.astype(np.float32),(0,0),5)).astype(np.float32),(0,0),5)
kw=np.zeros_like(w); kw[h]=q[:,5+1]; w=np.where(ins==7,kw,w)[...,None]
G=PH['front']; y0,x0=2*400,2*430; p=G[y0:y0+300,x0:x0+420]; p=p-np.stack([cv2.GaussianBlur(p[...,c],(0,0),45) for c in range(3)],-1); p=cv2.resize(p,None,fx=N.PPM/870/2,fy=N.PPM/870/2,interpolation=cv2.INTER_CUBIC); probe=stoffkorn(p,H,W,7)
ww=(1-w)*(ins[...,None]>0)+1e-3; b=np.stack([cv2.GaussianBlur(L[...,c]*ww[...,0],(0,0),sigmaX=60,sigmaY=30)/cv2.GaussianBlur(ww[...,0],(0,0),sigmaX=60,sigmaY=30) for c in range(3)],-1)
ziel=b*0.35+med*0.65+probe
d,sl=NA_[...,0],NA_[...,1]; g_=lambda m,s_: np.exp(-0.5*((d-m)/s_)**2); das=0.55+0.45*np.sin(sl*2*np.pi/0.0042)
typ=NA_[...,2]
T2=TEX2[ix[0],ix[1]]; B2=BAND[ix[0],ix[1]][...,None]; dt=DT[ix[0],ix[1]]
n3=-0.34*np.exp(-0.5*(dt/0.0012)**2)+0.16*np.exp(-0.5*((dt-0.0042)/0.0015)**2)-0.07*(dt<0.009)      # Schulternaht
ziel=ziel+n3[...,None]
t2l=np.stack([cv2.GaussianBlur(T2[...,c],(0,0),30) for c in range(3)],-1); T2=T2-0.5*(t2l-med)*(np.abs(t2l-med)<3); ziel=ziel*(1-B2)+T2*B2
ziel=ziel+KN[...,None]; L=L*(1-w)+ziel*w; dh=np.where(NA_[...,2]==2,NA_[...,0],9.); L=L-0.30*np.exp(-0.5*(dh/0.0016)**2)[...,None]
lo_=cv2.GaussianBlur(L.mean(-1).astype(np.float32),(0,0),16); rn=SEITE[ix[0],ix[1]]; L=L+(np.clip((med.mean()-0.16)-lo_,0,2)*0.85*rn*(ins<3))[...,None]
z=rng.normal(0,1,(H,W)).astype(np.float32); f1=cv2.GaussianBlur(z,(0,0),0.8); f1/=f1.std(); f2=cv2.GaussianBlur(np.roll(z,99,0),(0,0),sigmaX=2.2,sigmaY=3.4); f2/=f2.std(); f3=cv2.GaussianBlur(np.roll(z,777,1),(0,0),9); f3/=f3.std()
korn=0.022*f1+(0.012)*f2+(0.004+0.008*w[...,0])*f3; L=L+korn[...,None]
C=np.exp(L); g=C.mean(-1,keepdims=True); C=g+(C-g)*E('TEE_SAT',0.9); 
C=srgb(np.clip(lin(np.clip(C,0,255))*HELL,0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('tex.png')
# Feine Normalen aus Korn und Nähten
L=L.astype(np.float32); hh=(L.mean(-1)-cv2.GaussianBlur(L.mean(-1),(0,0),5)); hh=np.clip(hh,-0.25,0.25)*1.0; gx=cv2.Sobel(hh,cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh,cv2.CV_32F,0,1)/8; k=E('TEE_NRM',2.7); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)[::-1]).save('normal.png')
i=np.exp(med)[None,None]*np.exp(0.05*f1[:1024,:1024,None]+0.03*f2[:1024,:1024,None])*0.86; Image.fromarray(np.clip(i,0,255).astype(np.uint8)).save('innen.png')
# Druck: Lage aus dem Foto
J=json.load(open('decal.json')); D={}
for s_,n in (('v','front'),('h','back')):
    b=J[n]; P=N.F['rumpf_'+s_+'_Ph']; U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-0.01)&(U<1.01)&(V>-0.01)&(V<1.01); i,j=np.where(m); D['uv_'+s_]=np.dstack([U,V]); D['box_'+s_]=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])])
np.savez('druck.npz',**D)
