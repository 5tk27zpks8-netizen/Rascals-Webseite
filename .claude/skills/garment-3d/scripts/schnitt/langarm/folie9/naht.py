# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
M={'front_r':((322,838),(340,841),(380,842.5),(400,846),(430,851),(460,853),(480,850),(500,848.5),(520,849.5),(540,853),(560,851),(590,851.5),(620,853),(660,848.5),(690,843),(720,840),(745,838.5),(766,837)),
'front_L':((186,882),(192,876),(200,869),(210,864),(225,861),(245,858),(262,857),(275,859),(285,863),(293,868),(300,873)),'front_R':((786,875),(790,870),(797,863),(805,859),(815,857),(830,858),(845,860),(855,862),(868,865),(880,871),(890,877),(898,883),(903,887)),
'back_r':((326,840),(340,845),(360,848),(400,858),(450,861.5),(480,858.5),(500,856.5),(520,855.5),(560,857.5),(600,859.5),(640,857.5),(690,855.5),(715,847),(740,842),(765,836)),
'back_L':((209,878),(225,879),(240,880.5),(255,880),(270,877.5),(285,874),(303,869)),'back_R':((784,869),(800,876),(815,880),(830,882.5),(845,882.5),(860,880),(879,877))}
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-1.5,1.51,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],6); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(cv2.imread(n+'.png')[815:950],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,815])*2).astype(np.int32)],False,(0,0,255),1)
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
