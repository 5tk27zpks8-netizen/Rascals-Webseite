# Folie 46: Vorder- und Rückenansicht aus dem gemeinsamen Katalogbild freistellen, 1,3-fach auf die Arbeitsfläche 1088x1024 legen
import cv2,numpy as np
from scipy.ndimage import binary_fill_holes
I=cv2.imread('../kfol/46_15.png'); f=I.astype(np.float32); g=f.mean(2); W,H=1088,1024
bl=f[...,0]-f[...,2]   # Navy ist blauer als der beige Grund
m=((bl>4)|(g<88)).astype(np.uint8); m[880:]=0; m[:170]=0
gc=np.where(cv2.erode(m,np.ones((7,7)))>0,1,np.where(cv2.dilate(m,np.ones((9,9)))>0,np.where(m>0,3,2),0)).astype(np.uint8); cv2.grabCut(I,gc,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK); m=((gc==1)|(gc==3)).astype(np.uint8)
n,l,st,_=cv2.connectedComponentsWithStats(m); o=np.argsort(-st[1:,4])[:2]+1; o=sorted(o,key=lambda k:st[k,0])
S=1.30
for nam,k in zip(('front','back'),o):
    a=binary_fill_holes(l==k); x0,y0,w,h,_=st[k]; print(nam,x0,y0,x0+w,y0+h); cx=x0+w/2
    tx,ty=544-S*cx,60-S*y0; M=np.float32([[S,0,tx],[0,S,ty]]); print('lage',tx,ty)
    fl=cv2.erode(a.astype(np.uint8),np.ones((3,3)))>0; ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=f[yy,xx]; q=np.where(fl[...,None],f,lut[ix])
    R=cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255); A=cv2.warpAffine(cv2.GaussianBlur(a.astype(np.float32),(0,0),.7),M,(W,H),flags=cv2.INTER_LINEAR).clip(0,1); A=np.clip((A-.5)*2.2+.5,0,1)
    cv2.imwrite(nam+'.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite(nam+'_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('lage_'+nam+'.npy',[S,tx,ty])
