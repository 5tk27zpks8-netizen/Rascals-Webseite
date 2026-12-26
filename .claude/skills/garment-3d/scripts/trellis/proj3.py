import numpy as np, cv2, sys
SIDE=sys.argv[1]; SG=-1 if SIDE=='front' else 1
from PIL import Image
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
V=np.load(D+'V.npy'); VP=np.load(D+'V.npy'); T=np.load(D+'T.npy'); TL=np.load(D+'TL.npy'); uv=np.load(D+'uv.npy'); tex=np.load(D+'tex.npy')
H,W=tex.shape[:2]
import os; cat=np.array(Image.open(D+SIDE+os.environ.get('PROJ_SUFFIX','_rgba')+'.png')).astype(np.float32)/255.
cm=cat[...,3]>0.5; CH,CW=cm.shape
_h=cv2.cvtColor((cat[...,:3]*255).astype(np.uint8),cv2.COLOR_RGB2HSV)
PM=np.load(D+'printmask_'+SIDE+'.npy')
FAB=np.median(cat[...,:3][cm&(_h[...,1]>40)&(_h[...,2]<90)],0)
fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
ys,xs=np.where(cm); cb=(xs.min(),xs.max(),ys.min(),ys.max())

def project(sign, sx_, sz_, dx, dz, src=None):
    x=VP[:,0]*(-SG); z=VP[:,2]
    bx=(cb[1]-cb[0])/(x.max()-x.min()); bz=(cb[3]-cb[2])/(z.max()-z.min())
    cx=(cb[0]+cb[1])/2+dx; cz=(cb[2]+cb[3])/2+dz
    mx=(x.max()+x.min())/2; mz=(z.max()+z.min())/2
    if src is not None: x=src[:,0]*(-SG); z=src[:,2]
    px=cx+(x-mx)*bx*sx_; py=cz-(z-mz)*bz*sz_
    return np.c_[px,py]
f=4; cms=cv2.resize(cm.astype(np.uint8),(CW//f,CH//f),interpolation=cv2.INTER_AREA)>0
def sil(P,f=1):
    m=np.zeros((CH//f,CW//f),np.uint8)
    Q=np.round(P/f).astype(np.int32)
    for t in T: cv2.fillConvexPoly(m,Q[t],1)
    return m>0
def iou(a,b): return (a&b).sum()/max((a|b).sum(),1)
def score(p): return iou(sil(project(-1,*p),f),cms)
import os
if False:
    best=tuple(np.load(D+'fit_front.npy')); print('fit (gespeichert)',best)
else:
    p=[1.0,1.0,0.0,0.0]; best=score(p)
    for step in ([0.04,0.04,16,16],[0.02,0.02,8,8],[0.01,0.01,4,4],[0.005,0.005,2,2]):
        improved=True
        while improved:
            improved=False
            for k in range(4):
                for sgn in (-1,1):
                    q=list(p); q[k]+=sgn*step[k]; sc=score(q)
                    if sc>best: best,p,improved=sc,q,True
    print('fit iou %.3f'%best, [round(v,3) for v in p])
    best=(best,*p)
import json; json.dump([float(v) for v in best[1:]],open(D+'fit_'+SIDE+'.json','w'))
P=project(-1,*best[1:],src=V)
depth=SG*V[:,1]  # Blick von -Y: kleineres y = näher -> größere depth
# Z-Buffer
zb=np.full((CH,CW),-1e9,np.float32)
for i,t in enumerate(T):
    if -SG*fn[i,1]>0.05: continue  # Rückseite
    p=P[t]; x0,y0=np.floor(p.min(0)).astype(int); x1,y1=np.ceil(p.max(0)).astype(int)
    x0=max(x0,0);y0=max(y0,0);x1=min(x1,CW-1);y1=min(y1,CH-1)
    if x1<x0 or y1<y0: continue
    gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    a,b,c=p; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-9: continue
    l1=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/den; l2=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/den; l3=1-l1-l2
    ins=(l1>=-1e-4)&(l2>=-1e-4)&(l3>=-1e-4)
    d=l1*depth[t[0]]+l2*depth[t[1]]+l3*depth[t[2]]
    sub=zb[y0:y1+1,x0:x1+1]; upd=ins&(d>sub); sub[upd]=d[upd]
# Druck als flach aufgebrachter Stoffdruck: Bogenlänge entlang der Brust statt Parallelprojektion
WRAP=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
_x=VP[:,0]*(-SG); _sx=best[1]
bxs=(cb[1]-cb[0])/(_x.max()-_x.min())*_sx
cx0=(cb[0]+cb[1])/2+best[3]+(0-(_x.max()+_x.min())/2)*bxs
valid=zb>-1e8
dp=np.where(valid,zb,np.nan)*bxs
sl=np.diff(dp,axis=1); sl=np.nan_to_num(sl,nan=0.0); sl=np.clip(sl,-3,3)
sl=cv2.GaussianBlur(sl.astype(np.float32),(0,0),3)
ds=np.sqrt(1+sl**2)
c0=int(round(cx0))
smap=np.zeros((CH,CW),np.float32)
smap[:,c0+1:]=np.cumsum(ds[:,c0:],axis=1)[:,:CW-c0-1]
smap[:,:c0]=-np.cumsum(ds[:,:c0][:,::-1],axis=1)[:,::-1]
xs_=np.arange(CW,dtype=np.float32)[None,:]
mapX=(xs_+WRAP*(c0+smap-xs_)).astype(np.float32); mapY=np.repeat(np.arange(CH,dtype=np.float32)[:,None],CW,1)
CATW=cv2.remap(np.dstack([cat[...,:3],PM]).astype(np.float32),mapX,mapY,cv2.INTER_LINEAR)
print('Wrap',WRAP,'Mitte',c0,'max Zusatz px',float(np.nanmax(np.abs(smap-(xs_-c0))[valid])))
# Textur-Rasterung im UV-Raum
out=np.zeros((H,W,4),np.float32); wsum=np.zeros((H,W),np.float32)
outP=np.zeros((H,W,4),np.float32); wsP=np.zeros((H,W),np.float32)
U=uv[TL]  # (n,3,2)
cmero=cv2.erode(cm.astype(np.uint8),np.ones((9,9),np.uint8))>0
samples=[]
for i,t in enumerate(T):
    facing=SG*fn[i,1]
    if facing<0.12: continue
    q=U[i]*[W,H]; q[:,1]=H-q[:,1]
    x0,y0=np.floor(q.min(0)).astype(int); x1,y1=np.ceil(q.max(0)).astype(int)
    x0=max(x0,0);y0=max(y0,0);x1=min(x1,W-1);y1=min(y1,H-1)
    if x1<x0 or y1<y0: continue
    gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    a,b,c=q; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-12: continue
    l1=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/den; l2=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/den; l3=1-l1-l2
    ins=(l1>=-0.02)&(l2>=-0.02)&(l3>=-0.02)
    if not ins.any(): continue
    px=l1*P[t[0],0]+l2*P[t[1],0]+l3*P[t[2],0]; py=l1*P[t[0],1]+l2*P[t[1],1]+l3*P[t[2],1]
    d=l1*depth[t[0]]+l2*depth[t[1]]+l3*depth[t[2]]
    ix=np.clip(px.astype(int),0,CW-1); iy=np.clip(py.astype(int),0,CH-1)
    vis=ins&(d>=zb[iy,ix]-0.006)&cmero[iy,ix]
    if not vis.any(): continue
    col=cv2.remap(np.dstack([cat[...,:3],PM]),px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR)
    w=np.clip((facing-float(os.environ.get('PROJ_F0','0.3')))/0.15,0,1)
    wp=np.clip((facing-0.12)/0.12,0,1)
    yy,xx=np.nonzero(vis)
    colP=cv2.remap(CATW,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR)
    outP[y0+yy,x0+xx]+=colP[yy,xx]*wp; wsP[y0+yy,x0+xx]+=wp
    if w<=0: continue
    if facing<0.42 and os.environ.get('PROJ_NOPRINTFIX')!='1':   # bei druckfreier Vorlage (_flat) nicht nötig
        hh=cv2.cvtColor((np.clip(col[...,:3],0,1)*255).astype(np.uint8),cv2.COLOR_RGB2HSV)
        pr=(hh[...,1]>60)|(hh[...,2]<110)|((hh[...,2]>235)&(hh[...,1]<25))
        col[pr,:3]=FAB
    yy,xx=np.nonzero(vis)
    out[y0+yy,x0+xx]+=col[yy,xx]*w; wsum[y0+yy,x0+xx]+=w
proj=out/np.maximum(wsum,1e-6)[...,None]; wm=np.clip(wsum,0,1)
np.save(D+'proj_'+SIDE+'.npy',proj); np.save(D+'wm_'+SIDE+'.npy',wm)
projP=outP/np.maximum(wsP,1e-6)[...,None]; np.save(D+'projP_'+SIDE+'.npy',projP); np.save(D+'wmP_'+SIDE+'.npy',np.clip(wsP,0,1))
print('texel covered', int((wm>0).sum()), 'of', W*H)
