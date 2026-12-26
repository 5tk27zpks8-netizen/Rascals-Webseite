import numpy as np, cv2
from PIL import Image
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
N=2048
pos=np.load(D+'pos.npy'); nrm=np.load(D+'nrm.npy'); cov=np.load(D+'cov.npy')
# 1) Melange aus dem Katalog, Licht herausrechnen, kachelbar machen
_ca=np.array(Image.open(D+'front_rgba.png')).astype(np.float32)/255.
_al=cv2.erode((_ca[...,3]>0.5).astype(np.uint8),np.ones((25,25),np.uint8))>0
_hs=cv2.cvtColor((_ca[...,:3]*255).astype(np.uint8),cv2.COLOR_RGB2HSV)
_fm=_al&(_hs[...,1]>40)&(_hs[...,2]<90)
CATFAB=np.median(_ca[...,:3][_fm],0)
p=_ca[600:820,380:680,:3]; L=p.mean(-1)
hp=L-cv2.GaussianBlur(L,(0,0),4); sd=float(hp.std())/max(float(L.mean()),1e-3)*0.5; print('Navy Katalog',(CATFAB*255).round(1),'rel. Streuung',round(sd,4))
TARGET=CATFAB/1.2/0.735
_l=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); _s=lambda c: np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
CORR=_l(np.array([22.4,28.4,44.4])/255)/_l(np.array([40.6,43.8,55.7])/255)*_l(np.array([22.4,28.4,44.4])/255)/_l(np.array([34.9,37.8,48.8])/255)  # gemessen: Render v1 und v2 Brust vs. Katalog
CORR=CORR*_l(np.array([23,29,45])/255)/_l(np.array([24,28,41])/255)  # v3: Bauch Render vs. Katalog
TARGET=_s(_l(TARGET)*CORR)
rng=np.random.default_rng(7)
s_=1008/(705/0.785)
def octave(sig):
    n=rng.standard_normal((N,N)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),sig*s_); return n/n.std()
grain=0.6*octave(0.8)+0.4*octave(2.0)
# leichte Fadenrichtung (Maschen)
gr2=cv2.GaussianBlur(rng.standard_normal((N,N)).astype(np.float32),(0,0),sigmaX=0.7*s_,sigmaY=2.2*s_); gr2/=gr2.std()
g=(0.7*grain+0.3*gr2); g/=g.std()
base=TARGET[None,None,:]*(1+sd*1.1*g[...,None])
# 2) Ambient Occlusion (Falten-Tiefe), sanft
ao=np.array(Image.open(D+'ao.png').convert('L').resize((N,N),Image.BICUBIC)).astype(np.float32)/255.
ao=cv2.GaussianBlur(ao,(0,0),3.0)
base=base*(0.97+0.03*ao)[...,None]
mel=0.6*octave(1.6)+0.4*octave(5.0); mel/=mel.std(); base=base*(1+0.10*mel)[...,None]  # Melange: ca. ±3 RGB auf Navy  # AO nicht in die Farbe backen (Inselkanten wurden als Flecken sichtbar)
# 3) Kragen-Innenseite abdunkeln
top=pos[...,2]; zmax=pos[cov][:,2].max()
cxy=np.array([0.0, np.median(pos[cov&(top>zmax-0.03)][:,1])])
d=np.stack([cxy[0]-pos[...,0],cxy[1]-pos[...,1]],-1); dn=np.linalg.norm(d,axis=-1)+1e-6
inward=(nrm[...,0]*d[...,0]+nrm[...,1]*d[...,1])/dn
neck=cov&(top>zmax-0.09)&(dn<0.16)&(inward>0.25)
neckm=cv2.GaussianBlur(neck.astype(np.float32),(0,0),2)
# (Kragen-Innenseite ist jetzt echte Geometrie: Innenwand, kein Abdunkeln des Außenstoffs mehr)
print('Kragen-Innen-Texel',int(neck.sum()))
# Rippstrick an Saumbund und Halsbündchen (feine Längsrippen, ca. 4 mm Abstand)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
SCL=(1.25,1.0,0.95)  # Navy-Schnitt in smooth.py skaliert: Zonen (Saum, Bündchen, Nähte) im unskalierten TRELLIS-Raum auswerten
X,Y,Z=pos[...,0]/SCL[0],pos[...,1]/SCL[1],pos[...,2]/SCL[2]
hem=cov*(1-ss(-0.420,-0.412,Z))*(1-ss(0.262,0.272,np.abs(X)))
cuf=cov*(1-ss(-0.432,-0.422,Z))*ss(0.272,0.282,np.abs(X))
arcF=np.arctan2(Y+0.065,X-np.sign(X)*0.312)*0.045
rF=0.5+0.5*np.sin(2*np.pi*arcF/0.0035)
arcH=np.arctan2(Y,X)*0.30
rH=0.5+0.5*np.sin(2*np.pi*arcH/0.0045)
rn=np.hypot(X,Y-0.03)
col_=cov*ss(zmax-0.045,zmax-0.035,Z)*(1-ss(0.18,0.22,rn))
arcC=np.arctan2(Y-0.03,X)*0.12
rC=0.5+0.5*np.sin(2*np.pi*arcC/0.0035)
rib=hem*(rH-0.5)+cuf*(rF-0.5)  # Halsbündchen-Rippen kommen über band (Abstand zur Kante)
ribm=np.maximum.reduce([hem,cuf])
base=base*(1+0.32*rib-0.04*ribm)[...,None]  # Navy: Rippen brauchen mehr Hell-Dunkel als Grau
# Ansatznähte an Saum- und Ärmelbündchen (Doppelnaht)
sH=(np.exp(-((Z+0.414)/0.0010)**2)+np.exp(-((Z+0.408)/0.0010)**2))*cov*(1-ss(0.262,0.272,np.abs(X)))
sF=(np.exp(-((Z+0.427)/0.0010)**2)+np.exp(-((Z+0.421)/0.0010)**2))*cov*ss(0.272,0.282,np.abs(X))
base=base*(1-0.30*np.clip(sH+sF,0,1))[...,None]
# Tief gesetzte Schulternaht (Katalog: Naht von der Schulterkante bogenförmig zur Achsel), Doppelsteppung
xs=np.interp(Z,[-0.09,0.09,0.29,0.60],[0.226,0.238,0.292,0.292])
ax_=np.abs(X); zon=cov*ss(-0.10,-0.07,Z)*(1-ribm)
sS=zon*(np.exp(-((ax_-xs)/0.0011)**2)+0.8*np.exp(-((ax_-(xs-0.0055))/0.0009)**2))
sSide=cov*ss(-0.408,-0.40,Z)*(1-ss(-0.10,-0.07,Z))*ss(0.17,0.19,ax_)*(1-ss(0.29,0.30,ax_))*ss(0.5,0.7,np.abs(nrm[...,0]))*np.exp(-((Y-0.0)/0.0011)**2)
sS=np.clip(sS+sSide,0,1)
base=base*(1-0.30*sS)[...,None]
print('Schulternaht-Texel',int((sS>0.5).sum()))
print('Rippen-Texel',int((ribm>0.5).sum()))
# Halsausschnitt als echtes Rippbündchen: Abstand jedes Texels zur Halsöffnungskante
Vv=np.load(D+'V.npy'); Tt=np.load(D+'T.npy')
# Halskante = Punkte, die zugleich an der neuen Innenwand (freie Texturecke) und am Außenstoff liegen
UVt=np.load(D+'uv.npy'); TLt=np.load(D+'TL.npy')
fu=UVt[TLt].mean(1); wall=(fu[:,0]>0.17)&(fu[:,0]<0.24)&(fu[:,1]>0.94)
kq=lambda A: set(map(tuple,np.round(A,5)))
pw=kq(Vv[np.unique(Tt[wall])]); po=kq(Vv[np.unique(Tt[~wall])])
RP=np.array(sorted(pw&po))
RP=RP[RP[:,2]>0.3]
_d=np.linalg.norm(RP[:,None]-RP[None],axis=-1); np.fill_diagonal(_d,9)
_nn=np.argsort(_d,1)[:,:2]; _x=[]
for i in range(len(RP)):
    for j in _nn[i]:
        if _d[i,j]<0.05:
            for t in np.linspace(0,1,12,endpoint=False): _x.append(RP[i]+(RP[j]-RP[i])*t)
RP=np.array(_x)
print('Halskanten-Punkte',len(RP))
# dichter abtasten entlang der Kante reicht über Punkte (Abstand ~1 cm); Abstand je Texel
idx=np.nonzero(cov&(Z>0.25)); Pq=pos[idx]
dmin=np.full(len(Pq),9.0,np.float32)
for i in range(0,len(RP),64):
    dd=np.linalg.norm(Pq[:,None,:]-RP[None,i:i+64,:],axis=-1).min(1); dmin=np.minimum(dmin,dd)
dist=np.full(Z.shape,9.0,np.float32); dist[idx]=dmin
_m=(dist<1).astype(np.float32); _d=np.where(dist<1,dist,0).astype(np.float32)
dist=np.where(_m>0, cv2.GaussianBlur(_d,(0,0),1.0)/np.maximum(cv2.GaussianBlur(_m,(0,0),1.0),1e-4), 0.2)  # nur innerhalb der Insel glätten
ny_=nrm[...,0]*(-X)+nrm[...,1]*(0.03-Y); inward2=ny_/ (np.hypot(X,Y-0.03)+1e-6)
inner=cov*(1-ss(0.045,0.06,dist))*ss(0.0,0.3,inward2)
band=cov*(1-ss(0.023,0.026,dist))*(1-inner)
seam=cov*(np.exp(-((dist-0.0265)/0.0010)**2)+np.exp(-((dist-0.0300)/0.0010)**2))*(1-inner)
rB=0.5+0.5*np.sin(2*np.pi*(np.arctan2(Y-0.03,X)*0.12)/0.0035)
base=base*(1+0.30*band*(rB-0.5))[...,None]
base=base*(1-0.22*seam)[...,None]

vz=np.zeros_like(band)
# 4) Druck vorn (Brust) und hinten (senkrecht), Tinten-Farben flach aus dem Katalog
gf0=octave(0.45); gf0/=gf0.std()
def side_print(SIDE,sg):
    p4=np.load(D+'projP_'+SIDE+'.npy'); wm=np.load(D+'wmP_'+SIDE+'.npy'); col=np.clip(p4[...,:3],0,1)
    a_=np.clip(p4[...,3],0,1)*(wm>0.5)
    facing=sg*nrm[...,1]; a_=a_*np.clip((facing-0.12)/0.12,0,1)
    gx=np.clip(((X+0.4)/0.8*400).astype(int),0,399); gz=np.clip(((Z+0.55)/1.1*550).astype(int),0,549)
    fr_=np.full((550,400),9.0,np.float32); np.minimum.at(fr_,(gz[cov],gx[cov]),(-sg*Y)[cov]); fr_=cv2.erode(fr_,np.ones((3,3),np.uint8))
    a_[(-sg*Y)>fr_[gz,gx]+0.012]=0
    a_=ss(0.20,0.45,a_)
    a_=cv2.morphologyEx(a_.astype(np.float32),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))  # Druck deckend, keine Löcher aus JPEG-Rauschen
    hsv=cv2.cvtColor((col*255).astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)
    isred=(hsv[...,1]>80)&(hsv[...,2]<150)&((hsv[...,0]<15)|(hsv[...,0]>150))  # Linien sind dunkelrot, Buchstaben hell
    return a_,isred,col
pF,rF_,cF=side_print('front',-1); pB,rB_,cB=side_print('back',1)
pF=pF*0; pB=pB*0  # Drucke kommen als hochaufgelöste Decals (decal_prep.py / build.py), nicht in die Stofftextur
pr=np.maximum(pF,pB); isred=np.where(pF>=pB,rF_,rB_); colp=np.where((pF>=pB)[...,None],cF,cB)
W_INK=np.percentile(colp[(pr>0.9)&~isred],80,axis=0) if ((pr>0.9)&~isred).any() else np.array([0.92,0.92,0.92])
R_INK=np.array([73,30,47])/255.  # kräftigste Linienpixel (ohne Navy-Unschärfe)
print('Tinte weiß',(W_INK*255).round(),'rot',(R_INK*255).round(),'Druck-Texel vorn',int((pF>0.5).sum()),'hinten',int((pB>0.5).sum()))
ink=np.where(isred[...,None],R_INK,W_INK)/1.2/0.735
ink=ink*(1+0.012*gf0[...,None])  # Druck: nur feinste, ungerichtete Körnung
# Druckmaske über UV-Inselränder hinaus auffüllen, dann nur innerhalb der Insel weichzeichnen (keine dunklen Nahtlinien in den Buchstaben)
_m=cov.astype(np.float32); pr=pr.astype(np.float32)
for _ in range(6):
    _s=cv2.blur(pr*_m,(3,3)); _w=cv2.blur(_m,(3,3)); pr=np.where(_m>0,pr,np.where(_w>0,_s/np.maximum(_w,1e-6),pr)); _m=np.maximum(_m,(_w>0).astype(np.float32))
isred=cv2.dilate(isred.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)&~cov|isred
pr=cv2.GaussianBlur(pr,(0,0),0.6)
np.save(D+'pr_dbg.npy',np.stack([pF,pB,pr]))
out=base*(1-pr[...,None])+np.clip(ink,0,1/0.735)*pr[...,None]
# Innenseite des Halsbündchens (neue Geometrie, freie Texturecke)
r0,r1,c0,c1=0,100,372,472
rr=np.arange(r0,r1)[:,None].astype(np.float32); fr_=np.clip((rr-2)/68,0,1)
shade=0.80-0.22*fr_; shade=np.where(rr>=76,0.13,shade)  # Boden = Blick in den Rumpf, dunkel
cc=np.arange(c1-c0)[None,:].astype(np.float32)
wrib=0.5+0.5*np.cos(np.pi*cc)  # Rippen der Bündchen-Innenseite (Spaltenrichtung = Umfang)
blk=TARGET[None,None,:]*(shade*(1+0.07*(wrib-0.5)))[...,None]*(1+0.5*sd*g[r0:r1,c0:c1,None])

# Etikett innen hinten (Mitte hinten = 75 % des Umfangs)
lc=c0+2+int(0.75*96); 

out[r0:r1,c0:c1]=np.clip(blk,0,1)
out=out*0.735  # Albedo für nichtmetallischen Stoff (Metallic 0) auf Katalog-Helligkeit
Image.fromarray((np.clip(out,0,1)*255).round().astype(np.uint8)).save(D+'tex_new.png')
# Höhenkarte für Bump: Rippen an Bündchen + feine Fleece-Körnung, Druck glatt
gf=octave(0.45); gf=0.6*gf+0.4*octave(1.0); gf/=gf.std()  # feine, ungerichtete Fleece-Körnung
h=0.5+0.50*rib*2*(1-pr)+0.13*gf*(1-ribm)*(1-pr)-0.60*sS*(1-pr)
h=h+0.50*2*band*(rB-0.5)-0.50*np.clip(seam,0,1)-0.60*np.clip(sH+sF,0,1)  # dunkler Stoff: Rippen und Nähte müssen übers Relief kommen
h[r0:r1,c0:c1]=0.5+0.15*(wrib-0.5)*(rr<76)+0.04*g[r0:r1,c0:c1]
# Inselränder auffüllen (Padding), damit Filterung und Bump an UV-Kanten keine hellen Säume erzeugen
Mk=cov.copy(); Mk[r0:r1,c0:c1]=True
def pad(A,M,n=16):
    A=A.astype(np.float32).copy(); m=M.astype(np.float32)
    for _ in range(n):
        k=(3,3); s_=cv2.blur(A*(m[...,None] if A.ndim==3 else m),k); w_=cv2.blur(m,k)
        fill=(m==0)&(w_>0)
        if A.ndim==3: A[fill]=(s_[fill]/w_[fill][:,None])
        else: A[fill]=s_[fill]/w_[fill]
        m=np.where(fill,1.0,m)
    return A
out2=pad(np.clip(out,0,1),Mk); h=pad(h,Mk)
Image.fromarray((np.clip(out2,0,1)*255).round().astype(np.uint8)).save(D+'tex_new.png')
Image.fromarray((np.clip(h,0,1)*65535).astype(np.uint16)).save(D+'height.png')
print('Druck-Texel',int((pr>0.5).sum()))
