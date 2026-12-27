# Ausschnitte Foto/Modell gleicher Lage, aufgehellt -> z.png
import cv2,numpy as np,sys
a=cv2.imread('roh_front.png'); m=cv2.imread(sys.argv[1]+'/browser-gross-0.png'); u=m[900,3].astype(int); f=(np.abs(m.astype(int)-u).sum(2)>120).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(f); k=1+st[1:,4].argmax(); x,y,w,h=st[k][:4]
s=w/(890.-198.); M=cv2.warpAffine(m,np.float32([[1/s,0,198-x/s],[0,1/s,41-y/s]]),(1088,1024),flags=cv2.INTER_AREA); print('Maßstab',s,'Höhe Modell',h/s,'Foto',965-41)
g=lambda i:(255*(i/255.)**.5).astype(np.uint8); z=lambda i,x,y,w,h,k:cv2.resize(g(i[y:y+h,x:x+w]),(w*k,h*k),interpolation=cv2.INTER_CUBIC)
r=[np.hstack([z(a,*q,3),z(M,*q,3)]) for q in ((355,30,385,135),(330,560,385,160),(240,190,385,150),(500,740,385,150))]; cv2.imwrite('z.png',np.vstack([np.vstack(r[:2]),np.vstack(r[2:])]))
for n,(x,y,w,h) in dict(brust=(420,530,250,40),tasche=(430,620,220,180),bund=(380,845,300,30),aermel=(240,450,60,300),kapuze=(400,95,40,20),innen=(500,55,90,25),tief=(530,122,25,8)).items(): print(n,a[y:y+h,x:x+w].reshape(-1,3).mean(0)[::-1].round(1),M[y:y+h,x:x+w].reshape(-1,3).mean(0)[::-1].round(1))
