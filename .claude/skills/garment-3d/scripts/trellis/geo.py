# Position- und Normalenkarte im UV-Raum
import numpy as np
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
V=np.load(D+'V.npy'); T=np.load(D+'T.npy'); TL=np.load(D+'TL.npy'); uv=np.load(D+'uv.npy')
N=2048
fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); a3=np.linalg.norm(fn,axis=1)/2; fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
pos=np.zeros((N,N,3),np.float32); nrm=np.zeros((N,N,3),np.float32); cov=np.zeros((N,N),bool)
U=uv[TL]*N; U[...,1]=N-U[...,1]
e1=U[:,1]-U[:,0]; e2=U[:,2]-U[:,0]; a2=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2
ok=a3>1e-10; print('Texel pro Meter (Median):', np.median(np.sqrt(a2[ok]/a3[ok])).round(1))
for i,t in enumerate(T):
    q=U[i]; x0,y0=np.floor(q.min(0)).astype(int); x1,y1=np.ceil(q.max(0)).astype(int)
    x0=max(x0,0);y0=max(y0,0);x1=min(x1,N-1);y1=min(y1,N-1)
    if x1<x0 or y1<y0: continue
    gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    a,b,c=q; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-12: continue
    l1=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/den; l2=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/den; l3=1-l1-l2
    ins=(l1>=-0.03)&(l2>=-0.03)&(l3>=-0.03)
    yy,xx=np.nonzero(ins)
    p=(l1[ins,None]*V[t[0]]+l2[ins,None]*V[t[1]]+l3[ins,None]*V[t[2]])
    pos[y0+yy,x0+xx]=p; nrm[y0+yy,x0+xx]=fn[i]; cov[y0+yy,x0+xx]=True
np.save(D+'pos.npy',pos); np.save(D+'nrm.npy',nrm); np.save(D+'cov.npy',cov)
print('abgedeckt', int(cov.sum()))
