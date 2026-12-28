import numpy as np, cv2, sys
F=np.load('form.npz'); X=F['rumpf_v_X']; im=np.full((1100,2100,3),255,np.uint8)
def li(P,o,s,col,t=1): Q=np.stack([o[0]+P[:,0]*s,o[1]-P[:,1]*s],1); cv2.polylines(im,[np.round(Q*16).astype(np.int32)],False,col,t,cv2.LINE_AA,4)
s=2700; o=(500,1500)
for c in range(0,76,5): li(X[110:,c,1:3],o,s,(255-3*c,60,3*c))
al=np.vstack([F[k+'_X'].reshape(-1,3) for k in ('rumpf_v','rumpf_h')]+[F['kragen'].reshape(-1,3)]); zs=np.arange(.15,.55,.003); e=[]
for z in zs:
    m=np.abs(al[:,2]-z)<.004
    if m.any(): e.append((al[m,1].min(),al[m,1].max(),z))
e=np.array(e); li(e[:,[0,2]],o,s,(0,0,0),3); li(e[:,[1,2]],o,s,(0,0,0),3)
# Höhenlinien der Tiefe vorn
for r in range(100,189,4): li(np.c_[X[r,:,0],X[r,:,1]*1.0-(r-100)*0.0022+.2],(1300,900),1500,(0,120,0))
S=X[-1,:54]; li(np.c_[S[:,0]+.3,S[:,2]-.4],(1750,400),3000,(0,0,200),2)
cv2.imwrite('p.png',im)
