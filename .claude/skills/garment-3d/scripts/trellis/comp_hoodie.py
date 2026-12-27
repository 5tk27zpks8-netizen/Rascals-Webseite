# Stofftextur Hoodie (Folie 7): Navy-Fleece aus Katalogfarbe, Melange, Rippen an Saum/Bündchen, Ansatznähte,
# Hohlraum-Schatten aus der TRELLIS-Textur (Kapuze innen, Tasche). Drucke kommen als Decals (build.py).
import numpy as np, cv2, sys, os
from PIL import Image
from scipy.ndimage import gaussian_filter1d
D='/tmp/claude-0/s/711765397658/scratchpad/hd/'; N=2816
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
SH=np.load(D+'shell.npz'); TR=np.load(D+'trim.npz'); _gx,_gy=np.meshgrid((np.arange(N)+.5)/N,1-(np.arange(N)+.5)/N)
def isl(R_):   # UV-Insel: Maske und Koordinaten 0..1 (u nach rechts, v nach oben)
    u0,v0,u1,v1=R_; return cov&(_gx>u0-0.003)&(_gx<u1+0.003)&(_gy>v0-0.003)&(_gy<v1+0.003),np.clip((_gx-u0)/(u1-u0),0,1),np.clip((_gy-v0)/(v1-v0),0,1)
shl,_u,_v=isl(SH['ro']); _np,_ns=SH['so'].shape; _fi=(_u*(_np-1)).astype(np.float32); _fj=((1-_v)*(_ns-1)).astype(np.float32)
sS=cv2.remap(SH['so'],_fj,_fi,cv2.INTER_LINEAR); bkS=np.interp(_fi,np.arange(_np),SH['bk']); smS=np.interp(_fi,np.arange(_np),SH['smax'])
inr,_u2,_v2=isl(SH['ri']); _fi2=(_u2*(_np-1)).astype(np.float32); _fj2=((1-_v2)*(SH['si'].shape[1]-1)).astype(np.float32); sI=cv2.remap(SH['si'],_fj2,_fi2,cv2.INTER_LINEAR)
hemI,_uh,_vh=isl(TR['rumpf_rect']); cufI=np.zeros_like(cov); ribA=np.where(hemI,_vh*TR['rumpf_len'][1]/0.0050,0.); trS=np.where(hemI,_uh*TR['rumpf_len'][0],0.)
for _q in ('R','L'):
    _m,_uc,_vc=isl(TR[_q+'_rect']); cufI|=_m; ribA=np.where(_m,_vc*TR[_q+'_len'][1]/0.0040,ribA); trS=np.where(_m,_uc*TR[_q+'_len'][0],trS)
pokI=isl(TR['tasche_rect'])[0]; new=shl|inr|hemI|cufI
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
g=0.6*octave(0.8)+0.4*octave(2.0); g/=g.std()
base=TARGET[None,None,:]*(1+sd*1.1*g[...,None])
mel=0.6*octave(1.6)+0.4*octave(5.0); mel/=mel.std(); base=base*(1+float(os.environ.get('HD_MEL','0.045'))*mel)[...,None]
ao=np.array(Image.open(D+'ao.png').convert('L').resize((N,N),Image.BICUBIC)).astype(np.float32)/255.
_mc=cov.astype(np.float32); ao=np.where(cov,cv2.GaussianBlur(ao*_mc,(0,0),3.0)/np.maximum(cv2.GaussianBlur(_mc,(0,0),3.0),1e-3),1.0).astype(np.float32); ao=np.where(cov&(np.abs(pos[...,0])<0.235)&(pos[...,1]<0)&(np.abs(pos[...,2]+0.045)<0.03),np.maximum(ao,0.9),ao).astype(np.float32); base=base*(0.92+0.08*ao)[...,None]
# Hohlraum-Schatten der TRELLIS-Textur (grob, ohne den unbrauchbaren Druck)
lum=tex.mean(-1); med=np.median(lum[cov]); r=np.clip(lum/max(med,1e-4),0.45,1.0)
r=np.where(lum>med*1.6,1.0,r)  # helle Druckreste -> neutral
m=cov.astype(np.float32); rb=cv2.GaussianBlur(r*m,(0,0),6)/np.maximum(cv2.GaussianBlur(m,(0,0),6),1e-4)
rb=np.where(new|(pos[...,2]>0.20)|((np.abs(pos[...,0])<0.235)&(pos[...,1]<0.0)),1.0,rb); base=base*(0.55+0.45*rb)[...,None]
X,Y,Z=pos[...,0],pos[...,1],pos[...,2]
# Kontaktschatten direkt unter der Kapuzenkante (Katalog Rückansicht: schmale dunkle Linie, weich auslaufend)
from scipy.interpolate import PchipInterpolator as _P
_ax=np.abs(X); _d=_P(SH['ux'],SH['uz'])(np.clip(_ax,0,0.205))-Z
cs=cov&~new&(Y>0.05)&(nrm[...,1]>-0.2)&(_ax<0.205); cs=cs*(0.55*np.exp(-(np.maximum(_d,0)/0.006)**2)+0.22*np.exp(-(np.maximum(_d,0)/0.022)**2))*(_d>-0.05)*(1-ss(0.17,0.205,_ax))
_o=np.argsort(np.abs(SH['fx'])); _fx,_fz=np.abs(SH['fx'])[_o],SH['fz'][_o]; _bx=np.linspace(0,0.196,40); _bz=np.array([np.median(_fz[np.abs(_fx-q)<0.012]) for q in _bx])
_df=np.interp(_ax,_bx,_bz)-Z; fr=cov&~new&(Y<=0.05)&(_ax<0.20)&(Z>0.22)
cs=np.maximum(cs,fr*(0.42*np.exp(-(np.maximum(_df,0)/0.005)**2)+0.16*np.exp(-(np.maximum(_df,0)/0.016)**2)))
base=base*(1-cs)[...,None]
nk=fr*(1-ss(0.10,0.14,_ax)); sN=nk*(np.exp(-((_df-0.0060)/0.0009)**2)+np.exp(-((_df-0.0120)/0.0009)**2)); gN=nk*np.exp(-((_df-0.0090)/0.0013)**2)   # Doppelsteppung am Halsansatz
zH=-0.482; zC=-0.500
hem=hemI.astype(np.float32); cuf=cufI.astype(np.float32); rib=(hem+cuf)*(0.5*np.sin(2*np.pi*ribA)); ribm=np.maximum(hem,cuf)
base=base*(1+float(os.environ.get('HD_RIB_K','0.15'))*rib-0.07*ribm)[...,None]
_t=cov&~new&(np.abs(X)<0.275); _e=cov&~new&(np.abs(X)>0.23)
sH=(np.exp(-((Z+0.386)/0.0009)**2)+np.exp(-((Z+0.380)/0.0009)**2))*_t*(1-ss(0.262,0.272,np.abs(X)))
sF=(np.exp(-((Z+0.399)/0.0009)**2)+np.exp(-((Z+0.393)/0.0009)**2))*_e*ss(0.262,0.268,np.abs(X))
# Armansatznaht (Katalog vorn/hinten): Rille plus Steppung daneben
xA=np.interp(Z,[0.05,0.10,0.17,0.24,0.31,0.34],[0.231,0.236,0.250,0.271,0.302,0.318]); dA=np.abs(X)-xA; mA=cov&~new; mA=mA*ss(0.055,0.150,Z)*(1+0.35*(1-ss(0.12,0.17,Z)))*(1-ss(0.325,0.340,Z))*ss(0.12,0.3,np.abs(nrm[...,1]))
gA=np.exp(-(dA/0.0012)**2)*mA; sA=(np.exp(-((dA+0.0055)/0.0008)**2)+0.6*np.exp(-((dA+0.0105)/0.0008)**2))*mA; lA=np.exp(-((dA+0.0025)/0.0011)**2)*mA
KX=0.0625   # Kapuzennähte und 2,5-cm-Randband nach Katalog-Rückansicht (Doppelnähte)
on=shl*(bkS>0.5)*ss(0.0,0.004,sS)*(sS<smS); rimf=shl*np.clip(smS/0.045,0,1)*ss(0.030,0.040,smS)
sK=np.exp(-((np.abs(X)-KX)/0.0011)**2)*on
rimS=(np.exp(-((sS-0.0290)/0.0009)**2)+np.exp(-((sS-0.0355)/0.0009)**2))*rimf
sKs=np.clip(np.exp(-((np.abs(X)-KX-0.0045)/0.0008)**2)*on+np.exp(-((np.abs(X)-KX+0.0045)/0.0008)**2)*on+rimS,0,1)
base=base*(1-0.80*gA-0.48*sA+0.50*lA-0.26*sN-0.30*gN)[...,None]; sB=np.clip(sH+sF+sK+gA+0.6*gN,0,1); sKs=np.clip(sKs+0.8*sA+0.8*sN,0,1); base=base*(1-0.30*np.clip(sH+sF,0,1)-float(os.environ.get('HD_SEAMK','0.75'))*np.clip(sK,0,1)-0.50*sKs*shl+0.16*(np.exp(-((np.abs(X)-KX-0.0022)/0.0008)**2)*on+np.exp(-((sS-0.0322)/0.0011)**2)*rimf))[...,None]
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
oL=bez((396,611),(366,680),(337,755)); oR=bez((688,611),(714,680),(741,762))   # im Katalogfoto nachgemessen
poly=np.vstack([oL,[(337,860),(741,860)],oR[::-1]]).astype(np.int32)
SS=4; pmk=np.zeros((1024*SS,1024*SS),np.uint8); cv2.fillPoly(pmk,[poly*SS],255)
din=cv2.distanceTransform(pmk,cv2.DIST_L2,5)/SS; dout=cv2.distanceTransform(255-pmk,cv2.DIST_L2,5)/SS
sdf=cv2.resize((din-dout).astype(np.float32),(1024,1024),interpolation=cv2.INTER_AREA)
opn=np.zeros((1024*SS,1024*SS),np.uint8)
for c_ in (oL,oR,np.array([(395,608),(690,608)])): cv2.polylines(opn,[(c_*SS).astype(np.int32)],False,255,1)
dl=cv2.resize((cv2.distanceTransform(255-opn,cv2.DIST_L2,5)/SS).astype(np.float32),(1024,1024),interpolation=cv2.INTER_AREA)
def lined(Ls):   # Abstand zu Linien in Katalogpixeln
    q=np.zeros((1024*SS,1024*SS),np.uint8)
    for c_ in Ls: cv2.polylines(q,[(np.array(c_)*SS).astype(np.int32)],False,255,1)
    q=cv2.resize((cv2.distanceTransform(255-q,cv2.DIST_L2,5)/SS).astype(np.float32),(2048,2048),interpolation=cv2.INTER_AREA)
    return cv2.remap(q,(px*2).astype(np.float32),(py*2).astype(np.float32),cv2.INTER_LINEAR,borderValue=99)
iL=np.vstack([bez((421,613),(405,690),(352,790)),[(349,850)]]); iR=np.vstack([bez((660,613),(678,690),(731,798)),[(733,850)]])
dT=lined([[(398,614.5),(686,614.5)]]); dI=lined([iL,iR]); dJ=lined([iL+[5,1],iR+[-5,1]])
sd=cv2.remap(sdf,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR,borderValue=-99)
de=cv2.remap(dl,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR,borderValue=99)
pv=vis*ss(580,600,py)
lay=np.clip(sd/2.5+0.5,0,1)*pv                                   # Stofflage (gut 2–3 mm)
st=np.maximum(np.maximum(np.exp(-(dI/0.75)**2),0.8*np.exp(-(dJ/0.75)**2)),0.9*np.exp(-(dT/0.7)**2))*(sd>0)*pv   # Doppelsteppung des Eingriffs, Naht der Oberkante
stl=np.maximum(np.exp(-((dI-1.7)/0.8)**2),np.exp(-((dJ-1.7)/0.8)**2))*(sd>0)*pv*(de>6)
gap=np.exp(-(np.maximum(-sd,0)/3.0)**2)*(sd<0)*(de<8)*pv*ss(612,640,py)*(1-ss(780,800,py))
rim=np.exp(-((sd-1.2)/1.0)**2)*pv*(de<3)   # Kante der Lage fängt Licht   # Schatten im Eingriff
eds=np.exp(-((sd+1.0)/1.2)**2)*pv*(de<2.5)   # Schattenlinie außen an der Taschenkante
PKG=float(os.environ.get('HD_POCKET_GAIN','2.0')); base=base*np.clip(1-PKG*(0.30*st+0.65*gap+0.45*eds),0.15,2)[...,None]; _hl=(0.55*rim+0.42*stl)*(Z>-0.3845); base=base+(np.array([1.0,1.05,1.15],np.float32)*float(TARGET.mean())*_hl[...,None]).astype(np.float32)   # Nahtglanz neutral statt blau
print('Taschenlage-Texel',int((lay>0.5).sum()),'Stepp',int((st>0.5).sum()))
base=base*(1+0.35*pk)[...,None]
print('Taschen-Texel',int((reg>0.5).sum()))
# Faltenschatten der Vorderseite (gleiche Karte wie die Geometrie)
fo=cv2.remap(np.load(D+'folds.npy'),((532+938*X)*2).astype(np.float32),((489-915*(Z+0.007))*2).astype(np.float32),cv2.INTER_LINEAR)*1000*cov*(~new)*ss(0.05,0.5,-nrm[...,1])*np.where(np.abs(X)<0.236,1-ss(0.06,0.12,Z),1-ss(-0.01,0.03,Z))
fo+=float(os.environ.get('HD_FOLD_BACK','0.9'))*cv2.remap(np.load(D+'folds_back.npy'),((509-938*X)*2).astype(np.float32),((489-915*(Z+0.007))*2).astype(np.float32),cv2.INTER_LINEAR)*1000*cov*(~new)*ss(0.05,0.5,nrm[...,1])*(1-ss(0.05,0.13,Z)); fo=cv2.GaussianBlur(fo.astype(np.float32),(0,0),1.5)
base=base*np.clip(1+float(os.environ.get('HD_FOLD','1.0'))*(np.minimum(fo,0)*0.045+np.maximum(fo,0)*0.018),0.45,1.25)[...,None]
# echte Schattierung aus den Katalogfotos (katshade.py): Falten, Nähte, Taschenkante
_K=float(os.environ.get('HD_KAT','0.85')); _low=cov&~new
_kf=cv2.remap(np.load(D+'katshade_front.npy'),(532+938*X).astype(np.float32),(489-915*(Z+0.007)).astype(np.float32),cv2.INTER_CUBIC)*_low*ss(0.12,0.70,-nrm[...,1])
_kb=cv2.remap(np.load(D+'katshade_back.npy'),(509-938*X).astype(np.float32),(489-915*(Z+0.007)).astype(np.float32),cv2.INTER_CUBIC)*(_low+0.75*shl*ss(0.0,0.012,smS-sS))*ss(0.12,0.70,nrm[...,1])
_lf=cv2.remap(np.load(D+'katlow_front.npy'),(532+938*X).astype(np.float32),(489-915*(Z+0.007)).astype(np.float32),cv2.INTER_LINEAR)*ss(0.12,0.70,-nrm[...,1])*_low
_lb=cv2.remap(np.load(D+'katlow_back.npy'),(509-938*X).astype(np.float32),(489-915*(Z+0.007)).astype(np.float32),cv2.INTER_LINEAR)*ss(0.12,0.70,nrm[...,1])*_low
# Ärmel: Fotoschattierung weicher, an schrägen Flächen ausgeblendet (sonst flächige Flecken in den Schrägansichten)
_aw=ss(0.236,0.262,np.abs(X))*_low
for _n,_cx0,_sg,_no in (('front',532,1,-nrm[...,1]),('back',509,-1,nrm[...,1])):
    _q2=cv2.GaussianBlur(np.load(D+'katshade_'+_n+'.npy'),(0,0),float(os.environ.get('HD_ARMBLUR','2.4'))); _q2=cv2.remap(_q2,(_cx0+_sg*938*X).astype(np.float32),(489-915*(Z+0.007)).astype(np.float32),cv2.INTER_CUBIC)*ss(0.28,0.88,_no)
    if _n=='front': _kf=_kf*(1-_aw)+_q2*_aw
    else: _kb=_kb*(1-_aw)+_q2*_aw
_ach=ss(0.216,0.228,np.abs(X))*(1-ss(0.258,0.275,np.abs(X)))*ss(-0.20,-0.15,Z)*(1-ss(-0.07,-0.035,Z))*(1-ss(0.066,0.080,Y))*ss(-0.075,-0.055,Y)*_low   # enge Höhle zwischen Arm und Körper
_kf=_kf*(1-_ach); _kb=_kb*(1-_ach); _LK=float(os.environ.get('HD_KATLOW','0.70')); base=base*np.exp(_LK*np.minimum(_lf+_lb,0))[...,None]+(TARGET.mean()*np.array([0.85,0.98,1.17]))[None,None,:]*(np.exp(_LK*np.maximum(_lf+_lb,0))-1)[...,None]; base=base*(1-0.40*_ach)[...,None]
_r=np.clip((_kf+_kb)*(1+1.05*ss(0.236,0.262,np.abs(X))),-0.95,0.6)
base=base*np.exp(1.25*_K*np.minimum(_r,0))[...,None]+(TARGET.mean()*np.array([0.85,0.98,1.17]))[None,None,:]*((np.exp(_K*np.maximum(_r,0))-1)*(1-0.45*ss(0.236,0.262,np.abs(X))*_low)+0.10*_low*ss(0.0,0.5,nrm[...,1]))[...,None]   # Lichter neutral, sonst werden sie zu blau
lh=np.exp(-((Z+0.3835)/0.0010)**2)*_t+np.exp(-((Z+0.396)/0.0010)**2)*_e*ss(0.262,0.268,np.abs(X)); base=base*(1+1.05*lh)[...,None]   # helle Kante der Bundnaht
# Kapuze innen: zurückliegende, nach vorn zeigende Flächen über der Schulter im Schatten (Katalog: Inneres ~0,5x Körper)
# neue Innenfläche: Umgebungsverdeckung kräftig, unter der Nackennaht dunkle Tiefe, Mittelnaht im Futter
_im=inr.astype(np.float32); _ai=cv2.GaussianBlur(ao*_im,(0,0),sigmaX=24,sigmaY=7)/np.maximum(cv2.GaussianBlur(_im,(0,0),sigmaX=24,sigmaY=7),1e-3); _ao=np.clip((np.where(inr,_ai,ao)-0.15)/0.75,0,1); neck=inr*(1-ss(0.335,0.386,Z)); 
dk=inr*(1-(0.30+0.70*_ao))*0.9; dk=np.maximum(dk,neck*0.80); dk=cv2.GaussianBlur(dk.astype(np.float32),(0,0),2)*inr
_cx=np.abs(X-0.003); cn=inr*(Y>0.03)*ss(0.386,0.392,Z); base=base*(1-0.45*np.exp(-(_cx/0.0010)**2)*cn-0.20*np.exp(-((_cx-0.0045)/0.0008)**2)*cn)[...,None]
nt=inr*(Y>-0.02)*(np.exp(-((Z-0.3855)/0.0014)**2)); base=base*(1+0.55*nt-0.5*inr*(Y>-0.02)*np.exp(-((Z-0.3900)/0.0014)**2))[...,None]
dk=dk*ss(0.010,0.032,sI); dk=np.maximum(dk,0.74*inr*np.exp(-((sI-0.034)/0.017)**2)*ss(0.365,0.455,Z))   # tiefer Schatten hinter dem gerollten Saum
base=base*(1-float(os.environ.get('HD_HOOD_DARK','1.0'))*dk)[...,None]
for _q in ('R','L'):   # Ärmelöffnung innen dunkel
    _m,_uc,_vc=isl(TR[_q+'_rect']); _ln=TR[_q+'_len']; base=base*(1-0.72*_m*ss(_ln[3]+0.006,_ln[3]+0.016,_uc*_ln[0]))[...,None]
base=np.maximum(base,TARGET[None,None,:]*np.where(inr|cufI,0.16,0.50)[...,None])

if os.environ.get('DBG_HOOD'): base[...,0]=np.maximum(base[...,0],dk*0.9)
base=base.astype(np.float32)
# Farbton je Helligkeit direkt aus dem Katalogfoto (Median RGB je Leuchtdichte), statt Stoffanteile einzeln zu färben
_W=np.array([.2126,.7152,.0722]); _px=[]
for _s_ in ('front','back'):
    _im=np.array(Image.open(D+_s_+'.png').convert('RGB')).astype(np.float32)/255; _al=cv2.erode((np.array(Image.open(D+_s_+'_rgba.png').split()[-1])>127).astype(np.uint8),np.ones((9,9)))>0; _pm=cv2.dilate((np.load(D+'printmask_'+_s_+'.npy')>0.5).astype(np.uint8),np.ones((15,15)))>0; _ok=_al&~_pm&(_im.max(-1)<0.40)&(_im[...,2]>_im[...,0]*1.2); _px.append(_l(cv2.GaussianBlur(_im,(0,0),1.5)[_ok]))
_px=np.concatenate(_px); _yy=_px@_W; _q=np.quantile(_yy,np.linspace(0.01,0.99,25)); _lu=np.array([_px[(_yy>=a)&(_yy<=b)].mean(0) for a,b in zip(_q[:-1],_q[1:])]); _lu=np.stack([gaussian_filter1d(_lu[:,k],1.2,mode='nearest') for k in range(3)],1); _ly=_lu@_W; print('Farbkurve',(_s(_lu[[0,6,12,18,23]])*255).round().tolist())
_lin=_l(np.clip(base*0.735,0,1)); _Y=(_lin@_W)*float(os.environ.get('HD_HELL','1.80')); _k=float(os.environ.get('HD_K','2.4'))
_sel=cov&(np.abs(X)<0.15)&(np.abs(Z+0.06)<0.03)&(Y<0); print('Bauch Albedo',(_s(_lin[_sel].mean(0))*255).round(1),'Y',_Y[_sel].mean())
_Yf=np.clip(_Y*_k,1e-6,None); _rt=np.stack([np.interp(_Yf,_ly,_lu[:,k]/_ly) for k in range(3)],-1)/np.array([1.13,1.0,0.95]); _mx=0.85; out=_s(np.clip((_rt*_mx+(_lin/np.maximum(_lin@_W,1e-6)[...,None])*(1-_mx))*_Y[...,None],0,1)).astype(np.float32)
if os.environ.get('DBG_POCKET'): out[...,0]=np.maximum(out[...,0],lay*0.8); out[...,1]=np.maximum(out[...,1],st*0.8); out[...,2]=np.maximum(out[...,2],eds*0.8)
gf=0.6*octave(0.45)+0.4*octave(1.0); gf/=gf.std()
h=0.5+0.50*rib*2+0.13*gf*(1-ribm)+0.10*nt-0.60*sB-0.40*sKs+0.3*pk+1.20*lay-0.55*st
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
