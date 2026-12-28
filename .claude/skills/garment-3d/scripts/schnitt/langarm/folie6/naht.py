# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
M={'front_r':((311,862),(330,863),(360,863.5),(400,864),(470,864),(545,864),(620,864),(690,864.5),(730,865),(755,864.5),(774,863)),
'front_L':((169,864),(185,866),(205,866.5),(230,866.5),(255,866),(281,863)),'front_R':((803,863),(815,866),(835,867.5),(860,868),(885,868),(902,866)),
'back_r':((307,861),(330,863),(360,864),(400,864),(470,864),(545,864),(620,864),(690,864),(730,864),(755,863),(771,861)),
'back_L':((184,863),(200,866),(225,867),(250,866),(277,862)),'back_R':((796,861),(815,865),(840,867),(870,867.5),(899,865))}
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-3,3.01,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],25); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(np.clip((cv2.imread(n+'.png')[800:960].astype(np.float32)-14)*4,0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,800])*2).astype(np.int32)],False,(0,0,255),1)
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
