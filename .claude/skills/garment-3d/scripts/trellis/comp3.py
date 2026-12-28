import numpy as np, cv2
from PIL import Image
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
N=2048
pos=np.load(D+'pos.npy'); nrm=np.load(D+'nrm.npy'); cov=np.load(D+'cov.npy')
# 1) Melange aus dem Katalog, Licht herausrechnen, kachelbar machen
fr=np.array(Image.open(D+'katalog/front.png').convert('RGB')).astype(np.float32)/255.
p=fr[545:770,340:720]; L=p.mean(-1)
hp=L-cv2.GaussianBlur(L,(0,0),4); sd=float(hp.std()); print('Melange-Streuung Katalog',round(sd,4))
TARGET=np.array([0xA6,0xA7,0xAC])/255.*np.array([1.085,1.075,1.05])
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
base=base*(0.97+0.03*ao)[...,None]  # AO nicht in die Farbe backen (Inselkanten wurden als Flecken sichtbar)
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
X,Y,Z=pos[...,0],pos[...,1],pos[...,2]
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
base=base*(1+0.14*rib-0.04*ribm)[...,None]
# Ansatznähte an Saum- und Ärmelbündchen (Doppelnaht)
sH=(np.exp(-((Z+0.414)/0.0010)**2)+np.exp(-((Z+0.408)/0.0010)**2))*cov*(1-ss(0.262,0.272,np.abs(X)))
sF=(np.exp(-((Z+0.427)/0.0010)**2)+np.exp(-((Z+0.421)/0.0010)**2))*cov*ss(0.272,0.282,np.abs(X))
base=base*(1-0.22*np.clip(sH+sF,0,1))[...,None]
# Tief gesetzte Schulternaht (Katalog: Naht von der Schulterkante bogenförmig zur Achsel), Doppelsteppung
xs=np.interp(Z,[-0.09,0.09,0.29,0.60],[0.226,0.238,0.292,0.292])
ax_=np.abs(X); zon=cov*ss(-0.10,-0.07,Z)*(1-ribm)
sS=zon*(np.exp(-((ax_-xs)/0.0011)**2)+0.8*np.exp(-((ax_-(xs-0.0055))/0.0009)**2))
sSide=cov*ss(-0.408,-0.40,Z)*(1-ss(-0.10,-0.07,Z))*ss(0.17,0.19,ax_)*(1-ss(0.29,0.30,ax_))*ss(0.5,0.7,np.abs(nrm[...,0]))*np.exp(-((Y-0.0)/0.0011)**2)
sS=np.clip(sS+sSide,0,1)
base=base*(1-0.20*sS)[...,None]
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
base=base*(1+0.12*band*(rB-0.5))[...,None]
base=base*(1-0.22*seam)[...,None]

# V-Zwickel vorne unter dem Bündchen (Doppelnaht wie im Katalog)
dv=dist-0.030; front=(Y<0.0)
tri=np.abs(np.abs(X)-0.032*np.clip(1-dv/0.05,0,1))
vz=cov*front*(dv>0)*(dv<0.05)*np.exp(-(tri/0.0011)**2)*(1-inner)
base=base*(1-0.22*vz)[...,None]
print('Bündchen-Texel',int((band>0.5).sum()),'Innen',int((inner>0.5).sum()),'V',int((vz>0.5).sum()))
# Etikett innen am hinteren Bündchen (aus dem Katalogfoto ausgeschnitten)
lab=np.array(Image.open(D+'katalog/front.png').convert('RGB')).astype(np.float32)[52:92,486:556]/255.
LH,LW=lab.shape[:2]
lz=cov*(inner>0.3)*(Y>0.03)*(np.abs(X)<0.03)*(dist>0.006)*(dist<0.026)
yy,xx=np.nonzero(lz)
u=np.clip(((X[yy,xx]+0.03)/0.06)*(LW-1),0,LW-1); v=np.clip(((dist[yy,xx]-0.006)/0.020)*(LH-1),0,LH-1)
base[yy,xx]=lab[v.astype(int),(LW-1-u).astype(int)]*0.8
print('Etikett-Texel',len(yy))
# 4) Druck nur auf der Brust
proj4=np.load(D+'projP_front.npy'); wm=np.load(D+'wmP_front.npy'); proj=proj4[...,:3]
pr=np.clip(proj4[...,3],0,1)
facing=-nrm[...,1]
pr=pr*(wm>0.5)*np.clip((facing-0.12)/0.12,0,1)
# Tinten-Deckkraft: nur Pixel, die sich farblich vom Katalogstoff abheben (kein heller Rand um die Schrift)
_c=np.clip(proj,0,1); _hsv=cv2.cvtColor((_c*255).astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)/255.
_s=_hsv[...,1]; _v=_hsv[...,2]
ink=np.maximum.reduce([np.clip((0.50-_v)/0.12,0,1), np.clip((_s-0.28)/0.12,0,1), np.clip((_v-0.86)/0.05,0,1)*np.clip((0.15-_s)/0.1,0,1)])
pr=pr*ink
# Einzelne Pünktchen außerhalb des Motivs entfernen
_n,_l,_st,_=cv2.connectedComponentsWithStats((pr>0.3).astype(np.uint8))
_small=np.isin(_l,[i for i in range(1,_n) if _st[i,4]<60]); pr[_small]=0
print('entfernte Pünktchen',int(sum(1 for i in range(1,_n) if _st[i,4]<60)))
# Verdeckte Flächen (Falte hinter der Brust) bekommen keinen Druck: Tiefentest in Projektionsrichtung (von vorn, -Y)
_gx=np.clip(((X+0.4)/0.8*400).astype(int),0,399); _gz=np.clip(((Z+0.55)/1.1*550).astype(int),0,549)
_front=np.full((550,400),9.0,np.float32)
np.minimum.at(_front,(_gz[cov],_gx[cov]),Y[cov])
_front=cv2.erode(_front,np.ones((3,3),np.uint8))  # robust: kleinste Tiefe in der Nachbarschaft
occl=Y>_front[_gz,_gx]+0.012
print('verdeckte Drucktexel entfernt',int(((pr>0.05)&occl).sum()))
pr[occl]=0
pr=cv2.GaussianBlur(pr,(0,0),0.7)
out=base*(1-pr[...,None])+np.clip((0.90*proj+0.10*base)*(0.97+0.03*ao)[...,None],0,1)*pr[...,None]
out=np.where(pr[...,None]>0, out, base)
# Innenseite des Halsbündchens (neue Geometrie, freie Texturecke)
r0,r1,c0,c1=0,100,372,472
rr=np.arange(r0,r1)[:,None].astype(np.float32); fr_=np.clip((rr-2)/68,0,1)
shade=0.80-0.22*fr_; shade=np.where(rr>=76,0.13,shade)  # Boden = Blick in den Rumpf, dunkel
cc=np.arange(c1-c0)[None,:].astype(np.float32)
wrib=0.5+0.5*np.cos(np.pi*cc)  # Rippen der Bündchen-Innenseite (Spaltenrichtung = Umfang)
blk=TARGET[None,None,:]*(shade*(1+0.07*(wrib-0.5)))[...,None]*(1+0.5*sd*g[r0:r1,c0:c1,None])

# Etikett innen hinten (Mitte hinten = 75 % des Umfangs)
lc=c0+2+int(0.75*96); blk[5:14,lc-c0-5:lc-c0+5]=np.array([0.10,0.09,0.10])
blk[8:10,lc-c0-3:lc-c0+3]=np.array([0.55,0.25,0.28])
out[r0:r1,c0:c1]=np.clip(blk,0,1)
out=out*0.735  # Albedo für nichtmetallischen Stoff (Metallic 0) auf Katalog-Helligkeit
Image.fromarray((np.clip(out,0,1)*255).round().astype(np.uint8)).save(D+'tex_new.png')
# Höhenkarte für Bump: Rippen an Bündchen + feine Fleece-Körnung, Druck glatt
gf=octave(0.45); gf=0.6*gf+0.4*octave(1.0); gf/=gf.std()  # feine, ungerichtete Fleece-Körnung
h=0.5+0.35*rib*2*(1-pr)+0.06*gf*(1-ribm)*(1-pr)-0.25*sS*(1-pr)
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
