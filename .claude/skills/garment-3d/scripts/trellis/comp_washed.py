# Oversize washed (Folie 16): Washed-Stoff 1:1 aus dem Katalog projiziert (Licht herausgerechnet, flat.py),
# unsichtbare Zonen aus der TRELLIS-Textur in gleicher Statistik, feine Jersey-Struktur. Drucke als Decals.
import numpy as np, cv2, os
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; N=2048
cov=np.load(D+'cov.npy'); tex=np.load(D+'tex.npy')[...,:3]
pf=np.load(D+'proj_front.npy')[...,:3]; pb=np.load(D+'proj_back.npy')[...,:3]
wf=np.load(D+'wm_front.npy'); wb=np.load(D+'wm_back.npy')
nrm=np.load(D+'nrm.npy'); pos=np.load(D+'pos.npy')
ss=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
# Foto nur auf Flächen, die zur jeweiligen Kamera zeigen (Flanken sonst verzerrt/fleckig)
nb_=cv2.GaussianBlur(nrm[...,1].astype(np.float32),(0,0),5)   # geglättete Normale -> weiche, nicht ausgefranste Übergänge
wf=wf*ss(0.12,0.42,-nb_); wb=wb*ss(0.12,0.42,nb_)
wf=cv2.GaussianBlur(wf.astype(np.float32),(0,0),4); wb=cv2.GaussianBlur(wb.astype(np.float32),(0,0),4); ws=wf+wb
pr=(pf*wf[...,None]+pb*wb[...,None])/np.maximum(ws,1e-6)[...,None]; wc=np.clip(ws,0,1)
_l=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); _s=lambda c: np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
K=float(os.environ.get('OV_K','0.21'))   # Kalibrierung Render gegen Katalog (Helligkeit)
KF=float(os.environ.get('OV_KF','1.0'))   # Vorderfoto heller ausgeleuchtet als Rückenfoto
kk=K*(KF*wf+wb)/np.maximum(ws,1e-6)
STOPS=float(os.environ.get('OV_STOPS','2.5')); GAM=float(os.environ.get('OV_GAMMA','2.0'))   # Belichtung im Render um STOPS gesenkt, Albedo entsprechend heller
lin=_l(pr/1.2/0.735); mlin=np.median(lin[(ws>0.5)&cov],0)
# Bänder trennen: feine Washed-Körnung (< ca. 1 cm) verstärken, grobe Foto-Schattierung (Falten im Katalogfoto) dämpfen
lin=np.maximum(lin,1e-5); L0=cv2.GaussianBlur(lin.astype(np.float32),(0,0),float(os.environ.get('OV_BAND','10')))+1e-5
lin=mlin*(lin/L0)**GAM*(L0/mlin)**float(os.environ.get('OV_LOWK','0.45'))
alb=_s(np.clip(lin*(kk*2**STOPS)[...,None],0,1))
ok=cov&(wc>0.8)
# Ersatz für Zonen ohne Katalogsicht: TRELLIS-Textur auf Mittelwert/Streuung des projizierten Stoffs gebracht
# Ersatz für Flanken/Innenseiten: echte Washed-Struktur aus dem Bauch des Rückenfotos, gespiegelt gekachelt,
# triplanar über die 3D-Position im Katalogmaßstab (px/m aus der Silhouettenanpassung)
import json
dj=json.load(open(D+'decal.json')); PPM=0.5*(dj['back']['bx']+dj['back']['bz'])
src=np.array(Image.open(D+'back_flat.png')).astype(np.float32)[...,:3]/255.
y0,y1,x0,x1=[int(v) for v in os.environ.get('OV_TILE','600,860,330,650').split(',')]
tile=src[y0:y1,x0:x1]; tile=np.concatenate([tile,tile[::-1]],0); tile=np.concatenate([tile,tile[:,::-1]],1)
tile=tile/np.median(tile.reshape(-1,3),0)                      # nur Struktur, Farbe kommt vom Bauch
tile=np.maximum(tile,1e-3)**float(os.environ.get('OV_GAMMA','1.6'))*1.0; tile/=np.median(tile.reshape(-1,3),0)
th,tw=tile.shape[:2]
def samp(a,b):
    ia=np.mod((a*PPM).astype(int),tw); ib=np.mod((b*PPM).astype(int),th); return tile[ib,ia]
an=np.abs(nrm)+1e-6; an=an**4; an/=an.sum(-1,keepdims=True)
T3=samp(pos[...,1],-pos[...,2])*an[...,0:1]+samp(pos[...,0],-pos[...,2])*an[...,1:2]+samp(pos[...,0],pos[...,1])*an[...,2:3]
mu_p=np.median(alb[ok],0)
fb=np.clip(T3*mu_p,0,1)
w2=np.clip(wc,0,1).astype(np.float32)[...,None]
base=alb*w2+fb*(1-w2)
if os.environ.get('OV_DBG')=='1': base=base*0+np.dstack([1-w2[...,0],w2[...,0]*0.3,w2[...,0]*0.3])*0.15   # rot = Ersatz, grau = Foto
V=np.load(D+'V.npy'); zb={}
for sg in (-1,1):
    m=(V[:,1]*sg>0)&(np.abs(V[:,0])<0.40); xb=np.round(V[m,0]/0.01).astype(int); zz=V[m,2]
    d={}
    for xi,z in zip(xb,zz): d[xi]=min(d.get(xi,9),z)
    zb[sg]=d
xi=np.round(pos[...,0]/0.01).astype(int); sgm=np.where(pos[...,1]>0,1,-1)
zbot=np.full(xi.shape,9.0)
for sg in (-1,1):
    for k,z in zb[sg].items(): zbot[(xi==k)&(sgm==sg)]=z
dh=(pos[...,2]-zbot)*1000                                   # mm über der Saumkante
HM=float(os.environ.get('OV_HEM_MM','26'))
ph=np.mod(np.abs(pos[...,0])*1000,3.4); dash=np.clip(np.minimum(ph,2.6-ph)/0.35,0,1)*(ph<2.6)
hem=np.exp(-((dh-HM)/0.35)**2)*dash*(cov)*(np.abs(pos[...,0])<0.36)
fold=np.exp(-((dh-HM-2.5)/1.2)**2)*(np.abs(pos[...,0])<0.36)
base_hem=(hem,fold)
ao=np.array(Image.open(D+'ao.png').convert('L').resize((N,N),Image.BICUBIC)).astype(np.float32)/255.
base=base*(0.90+0.10*cv2.GaussianBlur(ao,(0,0),3.0))[...,None]
base=base*(1+0.55*base_hem[0][...,None]-0.10*base_hem[1][...,None])
rng=np.random.default_rng(3)
def oct_(sig):
    n=rng.standard_normal((N,N)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),sig); return n/n.std()
gf=0.6*oct_(0.9)+0.4*oct_(2.0); gf/=gf.std()
h=0.5+0.10*gf+0.35*base_hem[0]-0.25*base_hem[1]
def pad(A,M,n=16):
    A=A.astype(np.float32).copy(); m=M.astype(np.float32)
    for _ in range(n):
        s2=cv2.blur(A*(m[...,None] if A.ndim==3 else m),(3,3)); w2_=cv2.blur(m,(3,3))
        f=(m==0)&(w2_>0); A[f]=(s2/np.maximum(w2_,1e-6)[...,None] if A.ndim==3 else s2/np.maximum(w2_,1e-6))[f]; m=np.maximum(m,(w2_>0).astype(np.float32))
    return A
base=pad(np.clip(base,0,1),cov); h=pad(h,cov)
Image.fromarray((base*255).round().astype(np.uint8)).save(D+'tex_new.png')
Image.fromarray((np.clip(h,0,1)*65535).astype(np.uint16)).save(D+'height.png')
print('Katalogsicht',round(float(ok.sum()/cov.sum()),3),'Stoff sRGB',(alb[ok].mean(0)*255).round(1),'Ersatz',(fb[cov&~ok].mean(0)*255).round(1))
