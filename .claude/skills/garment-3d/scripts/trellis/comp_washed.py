# Oversize washed (Folie 16): Washed-Stoff 1:1 aus dem Katalog projiziert (Licht herausgerechnet, flat.py),
# unsichtbare Zonen aus der TRELLIS-Textur in gleicher Statistik, feine Jersey-Struktur. Drucke als Decals.
import numpy as np, cv2, os
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; N=2048
cov=np.load(D+'cov.npy'); tex=np.load(D+'tex.npy')[...,:3]
pf=np.load(D+'proj_front.npy')[...,:3]; pb=np.load(D+'proj_back.npy')[...,:3]
wf=np.load(D+'wm_front.npy'); wb=np.load(D+'wm_back.npy'); ws=wf+wb
pr=(pf*wf[...,None]+pb*wb[...,None])/np.maximum(ws,1e-6)[...,None]; wc=np.clip(ws,0,1)
_l=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); _s=lambda c: np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
K=float(os.environ.get('OV_K','0.32'))   # Kalibrierung Render gegen Katalog (Helligkeit)
alb=_s(np.clip(_l(pr/1.2/0.735)*K,0,1))
ok=cov&(wc>0.8)
# Ersatz für Zonen ohne Katalogsicht: TRELLIS-Textur auf Mittelwert/Streuung des projizierten Stoffs gebracht
mu_p,sd_p=alb[ok].mean(0),alb[ok].std(0); mu_t,sd_t=tex[cov].mean(0),tex[cov].std(0)
fb=np.clip((tex-mu_t)/np.maximum(sd_t,1e-4)*sd_p+mu_p,0,1)
w2=cv2.GaussianBlur(wc.astype(np.float32),(0,0),2.0)[...,None]
base=alb*w2+fb*(1-w2)
ao=np.array(Image.open(D+'ao.png').convert('L').resize((N,N),Image.BICUBIC)).astype(np.float32)/255.
base=base*(0.90+0.10*cv2.GaussianBlur(ao,(0,0),3.0))[...,None]
rng=np.random.default_rng(3)
def oct_(sig):
    n=rng.standard_normal((N,N)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),sig); return n/n.std()
gf=0.6*oct_(0.9)+0.4*oct_(2.0); gf/=gf.std()
h=0.5+0.10*gf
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
