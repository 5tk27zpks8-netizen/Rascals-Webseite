import numpy as np
from scipy.spatial import cKDTree
F=np.load('form.npz'); se=F['seam']; i0,i1=int(F['i0']),int(F['i1']); nf=int(F['nf']); print(i0,i1,len(F['u']))
for w in 'vh':
    X=F['rumpf_%s_X'%w][-1,i0:i1+1]; print(w,(np.linalg.norm(np.diff(X,axis=0),axis=1)*1e3).round(1)[:14]); ch=np.vstack([X[:-1]*(1-t)+X[1:]*t for t in np.linspace(0,1,9)]); print('Spalt mm',round(cKDTree(ch).query(se[:nf] if w=='v' else np.vstack([se[nf-1:],se[:1]]))[0].max()*1e3,2))
