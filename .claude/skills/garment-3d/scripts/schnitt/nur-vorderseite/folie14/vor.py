# Katalogfoto freistellen und auf die Arbeitsfläche 1088x1024 legen
import cv2,numpy as np,json
from scipy.ndimage import binary_fill_holes
p=cv2.imread('../k14_5.png')[...,:3].astype(np.float32); s,tx,ty=1.42,192.,66.; json.dump(dict(s=s,tx=tx,ty=ty),open('lage.json','w'))
bg=np.array([205,207,208],np.float32); a=np.clip((bg-p).mean(2)/180.,0,1); a=np.where(binary_fill_holes(a>0.5)&(cv2.erode((binary_fill_holes(a>0.5)).astype(np.uint8),np.ones((3,3)))>0),1,a); 
n,l,st,_=cv2.connectedComponentsWithStats((a>0.15).astype(np.uint8)); a=a*(l==1+int(np.argmax(st[1:,4])))
M=np.float32([[s,0,tx+.5*s-.5],[0,s,ty+.5*s-.5]])
fl=(a>0.98); fl=cv2.erode(fl.astype(np.uint8),np.ones((3,3)))>0; ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=p[yy,xx]; f=np.where(fl[...,None],p,lut[ix])
# Farbrauschen der Bildkompression herausnehmen, Helligkeit behalten
R=cv2.warpAffine(f,M,(1088,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255); A=cv2.warpAffine(a.astype(np.float32),M,(1088,1024),flags=cv2.INTER_LINEAR).clip(0,1)
O=R*A[...,None]+bg*(1-A[...,None]); cv2.imwrite('front.png',O.clip(0,255).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8))
