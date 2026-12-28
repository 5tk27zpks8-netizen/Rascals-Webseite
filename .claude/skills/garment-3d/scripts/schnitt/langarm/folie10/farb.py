# mittlere Farbe an gleichen Stellen: Foto gegen Browser ($1 = Ordner)
import sys; from PIL import Image; import numpy as np
d=sys.argv[1]
def bb(a): m=np.abs(a-a[3,3]).sum(2)>60; m[int(len(m)*.92):]=0; r=np.where(m.sum(1)>40)[0]; c=np.where(m[r[0]:r[-1]].sum(0)>30)[0]; return c[0],r[0],c[-1],r[-1]
for f,b,P in ((d+'/katalog.png',d+'/browser-gross-0.png',{'Brust':(.36,.32),'Bauch':(.5,.6),'Schulter':(.26,.19),'Bund':(.5,.95),'Ärmel':(.12,.4),'Kragen':(.29,.12)}),(d+'/katalog-hinten.png',d+'/browser-gross-4.png',{'Rücken':(.5,.4),'Schulter':(.27,.19),'Kragen':(.5,.05),'Bund':(.5,.95),'Ärmel':(.12,.4)})):
    A,B=[np.asarray(Image.open(q).convert('RGB')).astype(float) for q in (f,b)]; B=B[150:1640]; a,c=bb(A),bb(B); print(a,c,'B/H',round((a[2]-a[0])/(a[3]-a[1]),3),round((c[2]-c[0])/(c[3]-c[1]),3))
    for k,(x,y) in P.items():
        o=[]
        for I,(x0,y0,x1,y1) in ((A,a),(B,c)): X=int(x0+x*(x1-x0)); Y=int(y0+y*(y1-y0)); s=max(4,int((x1-x0)*.02)); o.append(I[Y-s:Y+s,X-s:X+s].reshape(-1,3).mean(0).round().astype(int).tolist())
        print(' ',k,o)
