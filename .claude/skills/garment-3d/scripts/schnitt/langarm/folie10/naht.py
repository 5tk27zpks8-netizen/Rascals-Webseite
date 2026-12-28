# Lage der Bund- und Bündchennaht: von Hand am Raster gemessen, im Umkreis von 4 Pixeln auf die dunkelste Linie gezogen
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter, gaussian_filter1d
M={'front_r':((309,880),(315,882),(330,887),(350,891.5),(400,896.5),(450,898.5),(540,899.5),(620,898.5),(680,895.5),(720,891),(750,885.5),(768,881.5),(777,879.5)),
'front_L':((173,926),(182,917),(200,903),(220,895.5),(240,892.5),(262,894),(275,902),(286,912)),'front_R':((798,914),(806,904),(820,896),(840,893.5),(858,897),(875,904),(890,916),(903,927)),
'back_r':((315,881),(322,883.5),(350,891),(400,898),(450,901),(550,902.5),(640,901.5),(700,897.5),(745,890.5),(768,883.5),(776,881)),
'back_L':((198,914),(212,914),(230,912),(265,908),(285,903.5),(297,900.5)),'back_R':((794,901),(805,907),(820,912),(850,915),(875,915.5),(896,915))}
Z={}; V={}
for k,P in M.items():
    P=np.array(P,float); x=np.arange(int(P[0,0]),int(P[-1,0])+1); y0=PC(P[:,0],P[:,1])(x); n=k.split('_')[0]; I=cv2.imread(n+'.png').astype(np.float32).mean(2); g=gaussian_filter(np.log(np.maximum(I,8)),(1.0,3)); o=np.arange(-1.5,1.51,.5); Y=(y0[:,None]+o); from scipy.ndimage import map_coordinates as mc
    C=mc(g,[Y,np.repeat(x[:,None],len(o),1)],order=1)-0.5*(mc(g,[Y-5,np.repeat(x[:,None],len(o),1)],order=1)+mc(g,[Y+5,np.repeat(x[:,None],len(o),1)],order=1))+0.02*o**2
    C=gaussian_filter1d(C,5,axis=0); y=y0+gaussian_filter1d(o[C.argmin(1)],6); Z[k]=np.c_[x,y]; V.setdefault(n,cv2.resize(np.clip((cv2.imread(n+'.png')[860:995].astype(np.float32)-14)*6,0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)); cv2.polylines(V[n],[np.round((Z[k]-[0,860])*2).astype(np.int32)],False,(0,0,255),1)
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(list(V.values())))
