# Schnellansicht nur der Form: Hoodie grau aus mehreren Winkeln (Software-Raster), vorn mit Fotokanten
import numpy as np,cv2,sys
Z=np.load('form.npz'); H=np.load('haube.npz'); G=[Z[t+'_X'] for t in ('rumpf_v','rumpf_h','arm_vL','arm_vR','arm_hL','arm_hR')]+[H['OUT'],H['INN']]
V=[];T=[];C=[];o=0
for k,Q in enumerate(G):
    n,m=Q.shape[:2]; i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel()+o; T.append(np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]); V.append(Q.reshape(-1,3)); C+=[k]*(2*len(a)); o+=n*m
V=np.vstack(V);T=np.vstack(T);C=np.array(C)
def bild(w,e,ce,sc,W,Hh):
    a,b=np.radians(w),np.radians(e); r=np.array([np.cos(a),np.sin(a),0]); f=np.array([-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),-np.sin(b)]); u=np.cross(r,f); P=np.stack([(V-ce)@r,(V-ce)@u,(V-ce)@f],1); q=np.c_[P[:,0]*sc+W/2,Hh/2-P[:,1]*sc]; t=P[T]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12; n*=-np.sign(n[:,2:]+1e-9); L=np.clip(n@np.array([-.35,.55,-.75]),0,1)*.75+.2
    zb=np.full((Hh,W),9.); im=np.full((Hh,W,3),235.); tp=q[T]
    for k in range(len(T)):
        p=tp[k]; x0,y0=np.maximum(np.floor(p.min(0)).astype(int),0); x1,y1=np.minimum(np.ceil(p.max(0)).astype(int),[W-1,Hh-1])
        if x1<x0 or y1<y0: continue
        d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b_=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; m=(b_>=-.01)&(c>=-.01)&(b_+c<=1.01); z=t[k,0,2]*(1-b_-c)+t[k,1,2]*b_+t[k,2,2]*c; m&=z<zb[y0:y1+1,x0:x1+1]
        if m.any(): zb[y0:y1+1,x0:x1+1][m]=z[m]; im[y0:y1+1,x0:x1+1][m]=L[k]*(np.array([235,215,200]) if C[k]==6 else np.array([170,200,235]) if C[k]==7 else np.array([215,215,215]))
    return im
if __name__=='__main__':
    ce=np.array([0,.03,.44]); s=float(sys.argv[1]) if len(sys.argv)>1 else 1350; W,Hh=700,560
    B=[bild(w,e,ce,s,W,Hh) for w,e in ((0,0),(45,6),(90,6),(135,6),(180,0),(225,6),(270,6),(20,40))]
    P=B[0].copy(); I=cv2.imread('roh_front.png'); M=np.float32([[s/870.,0,(0-544)/870.*s+W/2],[0,s/870.,Hh/2-(518/870.-.44)*s]]); K_=cv2.warpAffine(I,M,(W,Hh),borderValue=(255,)*3); g=cv2.Canny(cv2.GaussianBlur(K_,(0,0),1.3),18,40); P[g>0]=(0,0,255); K_=(255*(K_/255.)**.45)
    I=cv2.imread('roh_back.png')[:,::-1]; I=np.roll(I,1,1); I=I[:,::-1]; Mb=np.float32([[s/870.,0,(0-544)/870.*s+W/2],[0,s/870.,Hh/2-(518/870.-.44)*s]]); Kb=cv2.warpAffine(I,Mb,(W,Hh),borderValue=(255,)*3); g=cv2.Canny(cv2.GaussianBlur(Kb,(0,0),1.3),18,40); B[4]=B[4].copy(); B[4][g>0]=(0,0,255); B.append(255*(Kb/255.)**.45)
    cv2.imwrite('z.png',np.vstack([np.hstack([K_]+[P]+B[1:2]),np.hstack(B[2:5]),np.hstack([B[8],B[6],B[7]])]).astype(np.uint8))
