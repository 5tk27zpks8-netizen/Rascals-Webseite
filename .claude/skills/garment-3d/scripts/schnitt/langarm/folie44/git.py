# Raster zum Ablesen: git.py x0 y0 x1 y1 faktor gamma
import cv2,numpy as np,sys
x0,y0,x1,y1=map(int,sys.argv[1:5]); f=float(sys.argv[5]); g=float(sys.argv[6])
I=cv2.imread('roh_front.png')[y0:y1,x0:x1]; I=(255*(I/255.)**g).astype(np.uint8); I=cv2.resize(I,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC); st=int(sys.argv[7]) if len(sys.argv)>7 else 20
for x in range((x0//st+1)*st,x1,st): cv2.line(I,(int((x-x0)*f),0),(int((x-x0)*f),I.shape[0]),(0,255,255) if x%100==0 else (120,120,120),1); cv2.putText(I,str(x),(int((x-x0)*f)+2,12),0,.42,(0,255,255) if 1 else 0,1)
for y in range((y0//st+1)*st,y1,st): cv2.line(I,(0,int((y-y0)*f)),(I.shape[1],int((y-y0)*f)),(0,255,255) if y%100==0 else (120,120,120),1); cv2.putText(I,str(y),(2,int((y-y0)*f)-2),0,.42,(0,255,255),1)
cv2.imwrite('z.png',I)
