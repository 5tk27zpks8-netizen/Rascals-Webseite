# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
M={'front_r':((340,832),(360,832.5),(400,833),(450,833.4),(500,833.6),(545,833.3),(600,832.3),(650,831.5),(700,831),(738,831)),
'front_L':((191,850.5),(205,851.5),(225,852),(245,851.8),(265,851),(280,849.8),(292,848.3)),'front_R':((797,850),(812,851.3),(830,851.3),(850,850.6),(870,849.3),(885,847.8),(897,846.3))}
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-3,3.01,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],6); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(np.clip((cv2.imread(n+'.png')[800:935].astype(np.float32)-14)*4,0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,800])*2).astype(np.int32)],False,(0,0,255),1)
Z.update({'back_'+n:(Z['front_'+k]*[-1,1]+[1088,0])[::-1] for n,k in (('r','r'),('L','R'),('R','L'))})   # Rückseite: gleicher Schnitt gespiegelt
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
