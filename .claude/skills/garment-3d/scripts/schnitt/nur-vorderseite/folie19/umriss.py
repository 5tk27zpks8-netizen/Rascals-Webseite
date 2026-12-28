import numpy as np,cv2,sys
g=cv2.imread(sys.argv[1]); k=980/1.16; H,W=g.shape[:2]; f=870/k; M=np.float32([[f,0,533-W/2*f],[0,f,505+13-870*0.045*np.cos(np.radians(8))-H/2*f]]); G=cv2.warpAffine(g,M,(1088,1024),borderValue=(255,)*3).min(2)<235
P=cv2.warpAffine(np.load('maske.npy').astype(np.uint8)*255,np.float32([[.635,0,177.9],[0,.635,57]]),(1088,1024),flags=cv2.INTER_AREA)>127
t=lambda A,x: np.where(A[:,x])[0]; r=lambda A,y: np.where(A[y])[0]
print('x: oben Modell-Foto, unten'); print([(x,int(t(G,x).min()-t(P,x).min()),int(t(G,x).max()-t(P,x).max())) for x in range(215,860,30) if len(t(G,x)) and len(t(P,x))])
print('y: links, rechts'); print([(y,int(r(G,y).min()-r(P,y).min()),int(r(G,y).max()-r(P,y).max())) for y in range(100,900,40) if len(r(G,y)) and len(r(P,y))])
