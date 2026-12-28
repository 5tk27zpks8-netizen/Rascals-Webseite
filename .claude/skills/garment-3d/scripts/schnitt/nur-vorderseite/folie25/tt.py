import cv2,numpy as np,sys
def cr(i,lo=.06,hi=.82):
    bg=i[8,8].astype(int); m=np.abs(i.astype(int)-bg).sum(2)>40; H=i.shape[0]; m[int(H*hi):]=0; m[:int(H*lo)]=0; ys,xs=np.where(m); return i[ys.min()-6:ys.max()+6,max(xs.min()-6,0):xs.max()+6]
h=1300; q=lambda i:cv2.resize(i,(int(i.shape[1]*h/i.shape[0]),h),interpolation=cv2.INTER_AREA)
f=cr(cv2.imread('katalog-vorn.png'),0,1); b=cr(cv2.imread(sys.argv[1]+'/browser-gross-0.png'))
o=np.hstack([q(f),q(b)]).astype(float); cv2.imwrite('t.png',np.clip((o-110)*1.75,0,255)); cv2.imwrite('t0.png',o)
o=np.hstack([q(cv2.imread(sys.argv[1]+'/browser-gross-%d.png'%i)[100:1500]) for i in (1,2,4)]).astype(float); cv2.imwrite('t2.png',np.clip((o-110)*1.75,0,255))
