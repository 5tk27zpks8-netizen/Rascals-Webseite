# Ausschnitte Foto/Modell gleicher Lage, aufgehellt -> z.png (vorn), z2.png (hinten), dazu mittlere Farben
import cv2,numpy as np,sys
g=lambda i:(255*(i/255.)**.5).astype(np.uint8); z=lambda i,x,y,w,h,k:cv2.resize(g(i[y:y+h,x:x+w]),(w*k,h*k),interpolation=cv2.INTER_CUBIC)
def lade(n,b):
    a=cv2.imread('roh_%s.png'%n); al=cv2.imread(n+'_rgba.png',-1)[...,3]>127; Y,X=np.where(al); m=cv2.imread(sys.argv[1]+'/browser-gross-%d.png'%b); u=m[900,3].astype(int); f=(np.abs(m.astype(int)-u).sum(2)>120).astype(np.uint8); c,l,st,_=cv2.connectedComponentsWithStats(f); x,y,w,h=st[1+st[1:,4].argmax()][:4]; s=w/(X.max()-X.min()+1.); M=cv2.warpAffine(m,np.float32([[1/s,0,X.min()-x/s],[0,1/s,Y.min()-y/s]]),(1088,1024),flags=cv2.INTER_AREA); print(n,'Höhe Modell',round(h/s),'Foto',Y.max()-Y.min()+1); return a,M
R=dict(front=((355,30,385,200),(330,590,400,160),(150,190,385,200),(150,740,385,210)),back=((355,30,385,300),(150,190,300,230),(600,190,300,230),(500,740,385,210)))
F=dict(front=dict(brust=(420,470,250,60),tasche=(430,640,220,150),bund=(380,890,300,35),aermel=(200,450,50,300),kapuze=(400,130,30,20),innen=(500,110,90,40),tief=(530,190,25,12)),back=dict(ruecken=(660,420,90,250),kapuze=(440,120,200,100),bund=(380,890,300,35),aermel=(200,450,50,300)))
for n,b,o in (('front',0,'z.png'),('back',4,'z2.png')):
    a,M=lade(n,b); r=[np.hstack([z(a,*q,3),z(M,*q,3)]) for q in R[n]]; W=max(q.shape[1] for q in r); cv2.imwrite(o,np.vstack([np.pad(q,((0,0),(0,W-q.shape[1]),(0,0))) for q in r]))
    for k,(x,y,w,h) in F[n].items(): print(n,k,a[y:y+h,x:x+w].reshape(-1,3).mean(0)[::-1].round(1),M[y:y+h,x:x+w].reshape(-1,3).mean(0)[::-1].round(1))
