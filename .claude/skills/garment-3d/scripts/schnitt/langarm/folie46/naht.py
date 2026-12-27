# Gewellte Naht über Bund und Bündchen im Foto verfolgen (helle Kante über dunkler Linie): Weg geringster Kosten je Bild
import numpy as np, cv2
from scipy.ndimage import gaussian_filter, gaussian_filter1d
Z={}; bild=[]
for n,teile in (('front',{'r':(300,797,852,880),'L':(133,240,846,876),'R':(853,953,846,876)}),('back',{'r':(298,794,852,882),'L':(133,240,846,876),'R':(853,950,846,876)})):
    I=cv2.imread(n+'.png').astype(np.float32).mean(2); l=np.log(np.maximum(I,2)); a=cv2.imread(n+'_rgba.png',-1)[...,3]>127
    g=gaussian_filter(l,(0.8,1.2)); f=np.roll(g,4,0)-g   # hell 4 px darüber, dunkel hier
    for k,(x0,x1,y0,y1) in teile.items():
        xs=[x for x in range(x0,x1) if a[865 if k=='r' else 860,x]]; x0,x1=xs[0]+3,xs[-1]-3; C=-f[y0:y1,x0:x1].copy(); C[~a[y0:y1,x0:x1]]=1; m=np.arange(y0,y1); soll=(872-15*(1-np.abs((np.arange(x0,x1)-546)/250)**2.0)) if k=='r' else np.full(x1-x0,862.); C+=0.0016*(m[:,None]-soll[None])**2*(1 if k=='r' else .7)
        D=C.copy(); bt=np.zeros(D.shape,int)
        for j in range(1,D.shape[1]):
            p=np.pad(D[:,j-1],2,constant_values=1e9); q=np.stack([p[2+d_:2+d_+len(m)]+0.06*abs(d_) for d_ in (-1,0,1)]); b=q.argmin(0); D[:,j]+=q[b,np.arange(len(m))]; bt[:,j]=b-1
        y=np.zeros(D.shape[1],int); y[-1]=D[:,-1].argmin()
        for j in range(D.shape[1]-1,0,-1): y[j-1]=np.clip(y[j]+bt[y[j],j],0,len(m)-1)
        y=gaussian_filter1d(m[y].astype(float),1.6); Z[n+'_'+k]=np.c_[np.arange(x0,x1),y]; print(n,k,x0,x1,'y %.0f..%.0f'%(y.min(),y.max()),'Enden',y[0].round(),y[-1].round())
    V=cv2.resize(np.clip(cv2.imread(n+'.png')[835:950]*1.6,0,255).astype(np.uint8),None,fx=2,fy=2)
    for k in teile: cv2.polylines(V,[np.round((Z[n+'_'+k]-[0,835])*2).astype(np.int32)],False,(0,255,255),1)
    bild.append(V)
np.savez('naht.npz',**Z); cv2.imwrite('naht.png',np.vstack(bild))
