import numpy as np
from scipy.spatial import cKDTree as KD
F=np.load('form.npz'); KR,KU=F['kragen'],F['ku']; i0,i1=int(F['i0']),int(F['i1'])
fe=lambda Q: np.vstack([a*(1-t)+b*t for a,b in zip(Q[:-1],Q[1:]) for t in np.linspace(0,1,8)[:-1,None]])
X=np.vstack([fe(F['rumpf_v_X'][-1,i0:i1+1]),fe(F['rumpf_h_X'][-1,i0:i1+1])]); T=KD(X); 
A=np.vstack([np.vstack([fe(r) for r in F['rumpf_v_X'][-30:,i0-25:i1+26]]),np.vstack([fe(r) for r in F['rumpf_h_X'][-30:,i0-25:i1+26]])]); TA=KD(A)
for i in range(0,len(KU),8):
    d,j=T.query(KU[i]); e=[round(float(TA.query(KR[i,k])[0]*1e3),1) for k in (0,1,2,3)]; d=np.float64(d); q=X[j]-KU[i]; print(i,KU[i].round(3),'Rand',(d*1e3).round(1),(q*1e3).round(1),'Fuß',e)
