import cv2,numpy as np,sys
k=cv2.imread('katalog-vorn.png'); fg=cv2.imread('front_rgba.png',-1)[...,3]>250; q=k.min(2)[fg]; print('Foto',np.percentile(q,[2,10,25,50,75,90,98]))
for n in (0,1,2,4):
    m=cv2.imread(sys.argv[1]+'/browser-gross-%d.png'%n)[150:1480].astype(int); s=abs(m-np.array([124,116,111])).sum(2)>25; print(n,np.percentile(m.min(2)[s],[2,10,25,50,75,90,98]))
f=lambda i,x,y,s=90: round(float((i[y:y+s,x:x+s].astype(np.float32)-cv2.GaussianBlur(i[y:y+s,x:x+s].astype(np.float32),(0,0),2)).std()),2)
a=cv2.imread(sys.argv[1]+'/browser-gross-0.png',0); b=cv2.imread(sys.argv[1]+'/browser-gross-4.png',0); print('Gewebe Brust, Bauch, Rücken',f(a,820,620),f(a,820,900),f(b,800,700),'(Foto 1.43 1.66)')
