import numpy as np
F=np.load('form.npz'); i0,i1=int(F['i0']),int(F['i1']); print('i0,i1',i0,i1)
for t in ('rumpf_v','rumpf_h'):
    P,X=F[t+'_P'],F[t+'_X']; dP=np.diff(P[...,0],axis=1); dX=np.diff(X[...,0],axis=1)*1000
    r,c=np.where(dP<0.15); print(t,'P schmal/negativ',len(r),sorted(set(c))[:20],(r.min(),r.max()) if len(r) else '', 'min',dP.min().round(2))
    r,c=np.where(dX<0.1); print('   X',len(r),sorted(set(c))[:30],(r.min(),r.max()) if len(r) else '')
    for k in (135,150,165,180,188): print(k,P[k,i0-3:i0+5,0].round(1),P[k,i0-3:i0+5,1].round(1))
