# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
M={'front_r':((301,841),(320,840),(345,837.5),(370,836),(400,835.8),(440,836),(470,836),(500,836),(545,836),(590,836.3),(620,836),(660,836),(690,836),(740,836.5),(760,838.5),(775,841),(787,842)),
'front_L':((158,857),(170,854.5),(185,853.5),(210,853.5),(240,854),(258,855.5),(266,858)),'front_R':((819,857),(835,855),(850,852.5),(870,853),(885,855.5),(905,857),(922,859)),
'back_r':((307,836),(320,834),(350,831.5),(400,831),(450,831),(500,831),(545,831),(600,831),(650,831),(700,831),(740,832),(760,833.5),(777,835.5)),
'back_L':((180,850),(200,849),(225,849),(250,849),(268,850.5),(278,852)),'back_R':((811,852),(825,850.5),(845,850),(860,850.5),(880,851.5),(900,853),(913,855))}
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-1.5,1.51,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],6); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(np.clip((cv2.imread(n+'.png')[800:935].astype(np.float32)-14)*6,0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,800])*2).astype(np.int32)],False,(0,0,255),1)
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
