# Stofftextur Hoodie (Folie 7): Navy-Fleece aus Katalogfarbe, Melange, Rippen an Saum/Bündchen, Ansatznähte,
# Hohlraum-Schatten aus der TRELLIS-Textur (Kapuze innen, Tasche). Drucke kommen als Decals (build.py).
import numpy as np, cv2, sys, os
from PIL import Image
D='/tmp/claude-0/s/711765397658/scratchpad/hd/'; N=2560
pos=np.load(D+'pos.npy'); nrm=np.load(D+'nrm.npy'); cov=np.load(D+'cov.npy'); tex=np.load(D+'tex.npy')[...,:3]
tex=cv2.resize(tex,(N,N),interpolation=cv2.INTER_AREA) if tex.shape[0]!=N else tex
_ca=np.array(Image.open(D+'front_rgba.png')).astype(np.float32)/255.
_al=cv2.erode((_ca[...,3]>0.5).astype(np.uint8),np.ones((25,25),np.uint8))>0
_hs=cv2.cvtColor((_ca[...,:3]*255).astype(np.uint8),cv2.COLOR_RGB2HSV)
CATFAB=np.median(_ca[...,:3][_al&(_hs[...,1]>40)&(_hs[...,2]<90)],0)
p=_ca[600:820,380:680,:3]; L=p.mean(-1); hp=L-cv2.GaussianBlur(L,(0,0),4); sd=float(hp.std())/max(float(L.mean()),1e-3)*0.5
_l=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); _s=lambda c: np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
# Lichtkorrektur aus der Navy-Sweater-Kalibrierung (gleiches Studiolicht, gleiche Pipeline)
CORR=_l(np.array([22.4,28.4,44.4])/255)/_l(np.array([40.6,43.8,55.7])/255)*_l(np.array([22.4,28.4,44.4])/255)/_l(np.array([34.9,37.8,48.8])/255)
CORR=CORR*_l(np.array([23,29,45])/255)/_l(np.array([24,28,41])/255)
TARGET=_s(_l(CATFAB/1.2/0.735)*CORR)
print('Katalog-Stoff',(CATFAB*255).round(1),'Streuung',round(sd,4))
rng=np.random.default_rng(7); s_=1008/(705/0.785)
def octave(sig):
    n=rng.standard_normal((N,N)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),sig*s_); return n/n.std()
SH=np.load(D+'shell.npz'); u0,v0,u1,v1=SH['rect']; _gx,_gy=np.meshgrid((np.arange(N)+.5)/N,1-(np.arange(N)+.5)/N)
shl=cov&(_gx>u0-0.003)&(_gx<u1+0.003)&(_gy>v0-0.003)&(_gy<v1+0.003)     # neue Kapuzenfläche (hoodshell.py)
_np,_ns=SH['s'].shape; _fi=np.clip((_gx-u0)/(u1-u0)*(_np-1),0,_np-1).astype(np.float32); _fj=np.clip((v1-_gy)/(v1-v0)*(_ns-1),0,_ns-1).astype(np.float32)
sS=cv2.remap(SH['s'],_fj,_fi,cv2.INTER_LINEAR); pS=np.abs(np.interp(_fi,np.arange(_np),SH['phi']))   # Abstand vom Öffnungsrand (m), Winkel
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
g=0.6*octave(0.8)+0.4*octave(2.0); g/=g.std()
base=TARGET[None,None,:]*(1+sd*1.1*g[...,None])
mel=0.6*octave(1.6)+0.4*octave(5.0); mel/=mel.std(); base=base*(1+float(os.environ.get('HD_MEL','0.045'))*mel)[...,None]
ao=np.array(Image.open(D+'ao.png').convert('L').resize((N,N),Image.BICUBIC)).astype(np.float32)/255.
ao=cv2.GaussianBlur(ao,(0,0),3.0); base=base*(0.92+0.08*ao)[...,None]
# Hohlraum-Schatten der TRELLIS-Textur (grob, ohne den unbrauchbaren Druck)
lum=tex.mean(-1); med=np.median(lum[cov]); r=np.clip(lum/max(med,1e-4),0.45,1.0)
r=np.where(lum>med*1.6,1.0,r)  # helle Druckreste -> neutral
m=cov.astype(np.float32); rb=cv2.GaussianBlur(r*m,(0,0),6)/np.maximum(cv2.GaussianBlur(m,(0,0),6),1e-4)
_in=cov&(pos[...,2]>0.24)&(np.abs(pos[...,0])<0.17)&(pos[...,1]<0.16); rb=np.where(shl|_in,1.0,rb); base=base*(0.55+0.45*rb)[...,None]
X,Y,Z=pos[...,0],pos[...,1],pos[...,2]
# Kontaktschatten direkt unter der Kapuzenkante (Katalog Rückansicht: schmale dunkle Linie, weich auslaufend)
from scipy.interpolate import PchipInterpolator as _P
_ax=np.abs(X); _d=_P(SH['ux'],SH['uz'])(np.clip(_ax,0,0.205))-Z
cs=cov&~shl&(Y>0.05)&(nrm[...,1]>-0.2)&(_ax<0.205); cs=cs*(0.55*np.exp(-(np.maximum(_d,0)/0.006)**2)+0.22*np.exp(-(np.maximum(_d,0)/0.022)**2))*(_d>-0.05)*(1-ss(0.17,0.205,_ax))
base=base*(1-cs)[...,None]
zH=-0.482; zC=-0.500
hem=cov*(1-ss(zH+0.078,zH+0.084,Z))*(1-ss(0.255,0.265,np.abs(X)))
cuf=cov*(1-ss(zC+0.082,zC+0.088,Z))*ss(0.255,0.265,np.abs(X))
cxs=np.sign(X)*0.315  # Ärmelachse
rF=0.5+0.5*np.sin(2*np.pi*(np.arctan2(Y,X-cxs)*0.045)/0.0035)
rH=0.5+0.5*np.sin(2*np.pi*(np.arctan2(Y,X)*0.24)/0.0045)
rib=hem*(rH-0.5)+cuf*(rF-0.5); ribm=np.maximum(hem,cuf)
base=base*(1+float(os.environ.get('HD_RIB_K','0.45'))*rib-0.07*ribm)[...,None]
sH=(np.exp(-((Z-(zH+0.081))/0.0010)**2)+np.exp(-((Z-(zH+0.087))/0.0010)**2))*cov*(1-ss(0.255,0.265,np.abs(X)))
sF=(np.exp(-((Z-(zC+0.085))/0.0010)**2)+np.exp(-((Z-(zC+0.091))/0.0010)**2))*cov*ss(0.255,0.265,np.abs(X))
KX=0.0625   # Kapuzennähte und 2,5-cm-Randband nach Katalog-Rückansicht (Doppelnähte)
on=shl*(pS<62)*ss(0.0,0.004,sS); rimf=shl*(1-ss(104,118,pS))
sK=np.exp(-((np.abs(X)-KX)/0.0011)**2)*on
rimS=(np.exp(-((sS-0.0230)/0.0009)**2)+np.exp(-((sS-0.0295)/0.0009)**2))*rimf
sKs=np.clip(np.exp(-((np.abs(X)-KX-0.0045)/0.0008)**2)*on+np.exp(-((np.abs(X)-KX+0.0045)/0.0008)**2)*on+rimS,0,1)
sB=np.clip(sH+sF+sK,0,1); base=base*(1-0.30*np.clip(sH+sF,0,1)-float(os.environ.get('HD_SEAMK','0.55'))*np.clip(sK,0,1)-0.34*sKs+0.16*(np.exp(-((np.abs(X)-KX-0.0022)/0.0008)**2)*on+np.exp(-((sS-0.0262)/0.0011)**2)*rimf))[...,None]
print('Kapuzennaht-Texel',int((sK>0.5).sum()))
print('Rippen-Texel',int((ribm>0.5).sum()),'Naht-Texel',int((sB>0.5).sum()))
# Kängurutasche: feine Struktur (Nähte, Eingriffe) aus dem Katalogfoto übertragen, Licht per Hochpass entfernt
import json
J=json.load(open(D+'decal.json'))['front']
px=J['cx']+(X*(-J['SG'])-J['mx'])*J['bx']; py=J['cz']-(Z-J['mz'])*J['bz']
cat=np.array(Image.open(D+'front.png').convert('RGB')).astype(np.float32)/255.; lc=cat.mean(-1)
hpc=(lc-cv2.GaussianBlur(lc,(0,0),5))/np.maximum(cv2.GaussianBlur(lc,(0,0),5),0.02)
samp=cv2.remap(hpc.astype(np.float32),px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR)
gx=np.clip(((X+0.5)/1.0*500).astype(int),0,499); gz=np.clip(((Z+0.55)/1.1*550).astype(int),0,549)
fr_=np.full((550,500),9.0,np.float32); np.minimum.at(fr_,(gz[cov],gx[cov]),Y[cov]); fr_=cv2.erode(fr_,np.ones((3,3),np.uint8))
vis=cov&(-nrm[...,1]>0.25)&(Y<=fr_[gz,gx]+0.012)
reg=ss(296,316,px)*(1-ss(774,794,px))*ss(585,600,py)*(1-ss(852,866,py))*vis
pk=np.clip(samp,-0.5,0.5)*reg*0.6
# Tasche als aufgesetzte Lage: Umriss in Katalogpixeln (Oberkante, schräge Eingriffe, Seiten bis zum Bund)
def bez(p0,c,p1,n=40):
    t=np.linspace(0,1,n)[:,None]; return (1-t)**2*np.array(p0)+2*(1-t)*t*np.array(c)+t**2*np.array(p1)
oL=bez((397,610),(356,690),(338,790)); oR=bez((690,610),(718,690),(731,790))   # im Katalogfoto nachgemessen
poly=np.vstack([oL,[(338,860),(731,860)],oR[::-1]]).astype(np.int32)
SS=4; pmk=np.zeros((1024*SS,1024*SS),np.uint8); cv2.fillPoly(pmk,[poly*SS],255)
din=cv2.distanceTransform(pmk,cv2.DIST_L2,5)/SS; dout=cv2.distanceTransform(255-pmk,cv2.DIST_L2,5)/SS
sdf=cv2.resize((din-dout).astype(np.float32),(1024,1024),interpolation=cv2.INTER_AREA)
opn=np.zeros((1024*SS,1024*SS),np.uint8)
for c_ in (oL,oR,np.array([(395,608),(690,608)])): cv2.polylines(opn,[(c_*SS).astype(np.int32)],False,255,1)
dl=cv2.resize((cv2.distanceTransform(255-opn,cv2.DIST_L2,5)/SS).astype(np.float32),(1024,1024),interpolation=cv2.INTER_AREA)
sd=cv2.remap(sdf,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR,borderValue=-99)
de=cv2.remap(dl,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR,borderValue=99)
pv=vis*ss(580,600,py)
lay=np.clip(sd/2.5+0.5,0,1)*pv                                   # Stofflage (gut 2–3 mm)
st=(np.exp(-((de-3.2)/0.55)**2)+np.exp(-((de-6.0)/0.55)**2))*(sd>0)*pv   # Doppelsteppung an Oberkante und Eingriffen
gap=np.exp(-(np.maximum(-sd,0)/4.5)**2)*(sd<0)*(de<8)*pv*ss(612,640,py)*(1-ss(780,800,py))
rim=np.exp(-((sd-1.2)/1.0)**2)*pv*(de<3)   # Kante der Lage fängt Licht   # Schatten im Eingriff
eds=np.exp(-((sd+1.0)/1.2)**2)*pv*(de<2.5)   # Schattenlinie außen an der Taschenkante
PKG=float(os.environ.get('HD_POCKET_GAIN','2.3')); base=base*np.clip(1-PKG*(0.30*st+0.65*gap+0.45*eds)+PKG*0.18*rim,0.15,2)[...,None]
print('Taschenlage-Texel',int((lay>0.5).sum()),'Stepp',int((st>0.5).sum()))
base=base*(1+0.9*pk)[...,None]
print('Taschen-Texel',int((reg>0.5).sum()))
# Kapuze innen: zurückliegende, nach vorn zeigende Flächen über der Schulter im Schatten (Katalog: Inneres ~0,5x Körper)
rec=Y-fr_[gz,gx]
hin=cov&(-nrm[...,1]>0.05)
dk=np.maximum(ss(0.012,0.045,rec)*ss(0.20,0.26,Z)*(np.abs(X)<0.16)*hin, cov*ss(-0.08,-0.045,Y)*ss(0.33,0.36,Z)*(1-ss(0.10,0.13,np.abs(X)))*(nrm[...,1]<0.3))
dk=np.where(shl,1-ss(-0.030,-0.004,sS),dk); dk=cv2.GaussianBlur(dk.astype(np.float32),(0,0),3)
base=base*(1-float(os.environ.get('HD_HOOD_DARK','0.45'))*dk)[...,None]
print('Kapuze-innen-Texel',int((dk>0.5).sum()))
if os.environ.get('DBG_HOOD'): base[...,0]=np.maximum(base[...,0],dk*0.9)
out=base*0.735
if os.environ.get('DBG_POCKET'): out[...,0]=np.maximum(out[...,0],lay*0.8); out[...,1]=np.maximum(out[...,1],st*0.8); out[...,2]=np.maximum(out[...,2],eds*0.8)
gf=0.6*octave(0.45)+0.4*octave(1.0); gf/=gf.std()
h=0.5+0.50*rib*2+0.13*gf*(1-ribm)-0.60*sB-0.40*sKs+0.8*pk+1.20*lay-0.55*st
def pad(A,M,n=16):
    A=A.astype(np.float32).copy(); m=M.astype(np.float32)
    for _ in range(n):
        s2=cv2.blur(A*(m[...,None] if A.ndim==3 else m),(3,3)); w2=cv2.blur(m,(3,3))
        fill=(m==0)&(w2>0); A[fill]=(s2/np.maximum(w2,1e-6)[...,None] if A.ndim==3 else s2/np.maximum(w2,1e-6))[fill]; m=np.maximum(m,(w2>0).astype(np.float32))
    return A
out=pad(np.clip(out,0,1),cov); h=pad(h,cov)
Image.fromarray((np.clip(out,0,1)*255).round().astype(np.uint8)).save(D+'tex_new.png')
Image.fromarray((np.clip(h,0,1)*65535).astype(np.uint16)).save(D+'height.png')
print('ok')
