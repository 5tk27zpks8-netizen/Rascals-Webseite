# Texturen fuer Riemen, Einfassband und gebuerstetes Metall
import numpy as np, cv2, os
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; rng=np.random.default_rng(5)
NAVY=np.array([float(x) for x in os.environ.get('CAP_NAVY','31,37,52').split(',')])/255.
def nm(h,k): gx=cv2.Sobel(h.astype(np.float32),cv2.CV_32F,1,0)/8; gy=cv2.Sobel(h.astype(np.float32),cv2.CV_32F,0,1)/8; N=np.dstack([-gx*k,gy*k,np.ones_like(gx)]); N/=np.linalg.norm(N,axis=-1,keepdims=True); return Image.fromarray(((N*.5+.5)*255).round().astype(np.uint8))
def stoff(name,LX,LY,reihen,extra=None,mm=0.06):
    w,h=int(LX/mm),int(LY/mm); y,x=np.mgrid[0:h,0:w].astype(np.float32)*mm
    t=.5+.5*np.sin(2*np.pi*(x+.9*y)/1.0); n=cv2.GaussianBlur(rng.standard_normal((h,w)).astype(np.float32),(0,0),1.4); n/=n.std(); sl=cv2.GaussianBlur(rng.standard_normal((h,w)).astype(np.float32),(0,0),14); sl/=sl.std()
    st=np.zeros((h,w))
    def naht(d,s): ph=np.mod(s,3.5); return np.exp(-(d/.28)**2)*np.clip(np.minimum(ph,2.5-ph)/.35,0,1)*(ph<2.5)
    for r in reihen: st=np.maximum(st,naht(y-r,x))
    if extra: st=np.maximum(st,extra(x,y,naht))
    H=.5+.30*(t-.5)+.05*n+.4*st; a=NAVY*(1+.012*sl[...,None]+.02*n[...,None]+.12*(t[...,None]-.5))*(1+.25*st[...,None])
    Image.fromarray((np.clip(a,0,1)*255).round().astype(np.uint8)).save(D+name+'_alb.png'); nm(H,6).save(D+name+'_nrm.png')
stoff('riemen',122,20,[2.2,17.8],lambda x,y,f: np.maximum(f(x-14,y)*(y>2.2)*(y<17.8),f(x-20,y)*(y>2.2)*(y<17.8)))
stoff('einfass',140,24,[1.6,7.0])
h,w=512,512; b=cv2.GaussianBlur(rng.standard_normal((h,w)).astype(np.float32),(0,0),sigmaX=30,sigmaY=.55); b/=b.std()
y=np.linspace(0,1,h)[:,None]; g=.60+.17*np.cos(2*np.pi*(y*1.15-.12))+.05*np.cos(2*np.pi*3*y+1); m=np.clip(g+.020*b,0,1)
Image.fromarray((np.dstack([m*.985,m*.99,m*1.0])*255).astype(np.uint8)).save(D+'metall_alb.png'); nm(.5+.06*b,6).save(D+'metall_nrm.png')
