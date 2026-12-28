import numpy as np,cv2,sys
g=cv2.imread(sys.argv[1]); k=980/1.16; H,W=g.shape[:2]; f=870/k; M=np.float32([[f,0,533-W/2*f],[0,f,505+13-870*0.045*np.cos(np.radians(8))-H/2*f]]); G=cv2.warpAffine(g,M,(1088,1024),borderValue=(255,)*3)
K=np.clip(cv2.imread('katalog-vorn.png').astype(float)*4,0,255); r=lambda a: cv2.resize(a.astype(np.uint8)[10:330,350:720],None,fx=2.7,fy=2.7,interpolation=2); cv2.imwrite('ov.png',np.hstack([r(G),r(G*.5+K*.5),r(K)]))
