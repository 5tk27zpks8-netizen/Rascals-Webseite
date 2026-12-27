# Sichtbarkeit von vorn: Tiefenkarte aller Flächen mit 2 Punkten je Fotopixel
import numpy as np, cv2
from scipy.ndimage import map_coordinates
import netz as N
def _tiefe(k=2,sg=1):
    Z=np.full((1024*k,1088*k),9.,np.float32)
    for Q in [N.X[t] for t in N.T]+[N.HO,N.HI]:
        for _ in range(1): Q=np.repeat(np.repeat(Q,1,0),1,1)
        n,m=Q.shape[:2]; f=8; gi,gj=np.linspace(0,n-1,(n-1)*f+1),np.linspace(0,m-1,(m-1)*f+1); A=np.stack([cv2.remap(Q[...,c].astype(np.float32),*np.meshgrid(gj.astype(np.float32),gi.astype(np.float32)),cv2.INTER_LINEAR) for c in range(3)],-1).reshape(-1,3)
        A=A*[sg,sg,1]; x=np.round((A[:,0]*870+544)*k).astype(int); y=np.round((518-A[:,2]*870)*k).astype(int); g=(x>=0)&(y>=0)&(x<Z.shape[1])&(y<Z.shape[0]); np.minimum.at(Z,(y[g],x[g]),A[g,1])
    return Z
def sicht(PO,m,k=2,sg=1):   # sg=-1: von hinten, Pixel im Rückenfoto
    Z=_tiefe(k,sg); Z=cv2.erode(cv2.dilate(Z,np.ones((3,3))),np.ones((3,3))); out=np.zeros(PO.shape[:2],np.float32); P=PO[m]*[sg,sg,1]; z=map_coordinates(Z,[(518-P[:,2]*870)*k,(P[:,0]*870+544)*k],order=0,mode='nearest'); out[m]=P[:,1]<z+0.004; return out
def innen(T): a=np.zeros((4096,4352),np.uint8); cv2.fillPoly(a,[np.round((T+.5)*4*16).astype(np.int32)],1,shift=4); return a
