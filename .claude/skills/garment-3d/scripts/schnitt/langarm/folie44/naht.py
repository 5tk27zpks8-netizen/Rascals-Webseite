# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
M={'front_r':((331,828.5),(350,828),(365,828),(385,826.5),(400,826),(440,825),(500,825),(530,825),(545,826.5),(560,828.5),(580,830),(600,831),(640,831),(680,832),(700,830.8),(720,831.8),(740,833),(754,833.5)),
'front_L':((199,899.5),(215,901),(240,902),(260,902.5),(290,904.5),(308,904.5),(318,902.5)),'front_R':((769,907.5),(790,908.5),(820,908.8),(850,908.2),(872,908.5),(886,906.5))}
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-3,3.01,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],6); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(np.clip((cv2.imread(n+'.png')[800:935].astype(np.float32)-14)*4,0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,800])*2).astype(np.int32)],False,(0,0,255),1)
_z=Z['front_r']; _z[:,1]-=6*(1-np.abs(2*np.linspace(0,1,len(_z))-1)**3.5)   # Bauch steht vor: Naht vorn leicht angehoben wie der Saum
Z.update({'back_'+n:(Z['front_'+k]*[-1,1]+[1088,0])[::-1] for n,k in (('r','r'),('L','R'),('R','L'))})   # Rückseite: gleicher Schnitt gespiegelt
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
