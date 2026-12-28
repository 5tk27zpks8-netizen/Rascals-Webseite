import cv2,numpy as np
g=cv2.imread('grey0.png'); k=980/1.16; H,W=g.shape[:2]; f=870/k; M=np.float32([[f,0,533-W/2*f],[0,f,505+13-870*0.045*np.cos(np.radians(8))-H/2*f]]); G=cv2.warpAffine(g,M,(1088,1024),borderValue=(255,)*3)
P=cv2.warpAffine(cv2.imread('katalog-original.png')[...,:3],np.float32([[.635,0,177.9],[0,.635,57]]),(1088,1024),flags=cv2.INTER_AREA,borderValue=(255,)*3); P=(255*(P/255.)**.5).astype(np.uint8)
o=np.hstack([G,(G*.5+P*.5).astype(np.uint8)])[60:960]; cv2.imwrite('ganz.png',o)
