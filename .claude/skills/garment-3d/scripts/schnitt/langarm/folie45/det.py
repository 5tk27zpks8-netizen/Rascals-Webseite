# Ausschnitte Foto/Modell gleicher Lage, aufgehellt -> z.png
import cv2,numpy as np,sys
a=cv2.imread('roh_front.png'); m=cv2.imread(sys.argv[1]+'/browser-gross-0.png'); u=m[900,3].astype(int); f=(np.abs(m.astype(int)-u).sum(2)>120).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(f); k=1+st[1:,4].argmax(); x,y,w,h=st[k][:4]
s=w/(899-189.); M=cv2.warpAffine(m,np.float32([[1/s,0,189-x/s],[0,1/s,63-y/s]]),(1088,1024),flags=cv2.INTER_AREA); print('Maßstab',s,'Höhe Modell',h/s,'Foto',935-63)
g=lambda i:(255*(i/255.)**.5).astype(np.uint8); z=lambda i,x,y,w,h,k:cv2.resize(g(i[y:y+h,x:x+w]),(w*k,h*k),interpolation=cv2.INTER_CUBIC)
r=[np.hstack([z(a,*q,4),z(M,*q,4)]) for q in ((430,50,250,110),(330,780,250,150),(270,150,250,110),(185,790,250,150))]; cv2.imwrite('z.png',np.vstack([np.vstack(r[:2]),np.vstack(r[2:])]))
for n,(x,y,w,h) in dict(brust=(360,520,350,250),bund=(380,850,300,40),aermel=(230,450,60,300),kragen=(530,125,60,12),innen=(490,82,40,10)).items(): print(n,a[y:y+h,x:x+w].reshape(-1,3).mean(0)[::-1].round(1),M[y:y+h,x:x+w].reshape(-1,3).mean(0)[::-1].round(1))
