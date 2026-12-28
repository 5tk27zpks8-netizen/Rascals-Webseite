# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
b_=dict(r=((309,874),(325,879),(350,881),(400,881),(470,881.5),(545,881.5),(620,881.5),(690,881),(740,880),(765,878),(784,873)),L=((116,882),(125,885.5),(145,887.5),(165,888),(185,887),(208,883)),R=((884,886),(900,890),(925,892),(950,891),(975,886)))
M={'back_'+k:v for k,v in b_.items()}; sp_=lambda v: tuple((1088-x,y) for x,y in v[::-1]); M.update(front_r=sp_(b_['r']),front_L=sp_(b_['R']),front_R=sp_(b_['L']))   # Vorderseite gespiegelt
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-3,3.01,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],25); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(np.clip((cv2.imread(n+'.png')[800:960].astype(np.float32)-14)*4,0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,800])*2).astype(np.int32)],False,(0,0,255),1)
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
