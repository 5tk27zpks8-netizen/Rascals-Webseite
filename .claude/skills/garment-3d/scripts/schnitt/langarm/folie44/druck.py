# Folie 44: Vereinslogo (weiß, aus dem Motivordner) per ECC deckungsgleich auf das Foto gelegt. Ausgabe: decal_front.png (volle Logoauflösung), decal.json, Druckmasken
import cv2,numpy as np,json
from PIL import Image
M='/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/hellenstein-rascals-weiss.png'
A=np.array(Image.open(M).convert('RGBA')).astype(np.float32); a=A[...,3]/255; h,w=a.shape; print('Logo',w,h)
I=cv2.imread('roh_front.png').astype(np.float32).mean(2); x0,y0,x1,y1=390,210,700,536; k=4
_g=np.median(I[y0:y1,x0:x0+8]); print('Grund',_g)
T=np.clip((cv2.resize(I[y0:y1,x0:x1],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)-_g)/(250-_g),0,1).astype(np.float32)
s=w/(k*278.); a_=cv2.GaussianBlur(a,(0,0),max(s*k*.45,.1)); W0=np.float32([[s,0,-s*k*(405-x0)],[0,s,-s*k*(226-y0)]])
cc,W1=cv2.findTransformECC(T,a_,W0,cv2.MOTION_AFFINE,(3,300,1e-7),None,5)
# Bogenschrift, Helm und die zwei Zeilen darunter sitzen im Foto etwas anders zueinander als in der Vorlage: jedes Teil einzeln anlegen
n_,lab,st_,ce=cv2.connectedComponentsWithStats((a>.35).astype(np.uint8)); TE=[[],[],[],[]]
for q in range(1,n_): y=ce[q,1]/h; TE[0 if y<.28 else 1 if y<.755 else 2 if y<.937 else 3].append(q)
from scipy.ndimage import distance_transform_edt as edt; ix=edt(lab==0,return_distances=False,return_indices=True); vl=lab[ix[0],ix[1]]
X_,Y_=np.meshgrid(np.arange(T.shape[1]),np.arange(T.shape[0])); teile=[]
row=(T>.5).sum(1); lee=lambda lo,hi: (lo-y0)*k+int(np.argmin(np.convolve(row,np.ones(9),'same')[(lo-y0)*k:(hi-y0)*k])); SP=lee(440,452),lee(496,507); print('Leerzeilen',[y0+v/k for v in SP])
for t in TE:
    b=np.where(np.isin(vl,t),a,0).astype(np.float32); b_=cv2.GaussianBlur(b,(0,0),max(s*k*.45,.1)); mk=np.zeros(T.shape,np.uint8); q=len(teile)
    if q<2:   # Bogen und Helm greifen ineinander: Maske aus der groben Lage
        g=cv2.warpAffine(b,W1,(T.shape[1],T.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); an=cv2.dilate(((cv2.warpAffine(a,W1,(T.shape[1],T.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)-g)>.3).astype(np.uint8),np.ones((9,9))); mk=cv2.dilate((g>.3).astype(np.uint8),np.ones((25,25)))*(1-an); W1_=W1.copy()
    else:     # Textzeilen: durch die Leerzeile im Foto sauber trennbar, Startlage aus den Umrissen
        mk[SP[0]:SP[1]] =1 if q==2 else 0
        if q==3: mk[SP[1]:]=1
        bb=lambda q: [(v[0],v[-1]) for v in (np.where(q.sum(0)>2)[0],np.where(q.sum(1)>2)[0])]; (ax,ay),(tx,ty)=bb(b>.5),bb((T*mk)>.5); W1_=np.float32([[(ax[1]-ax[0])/(tx[1]-tx[0]),0,0],[0,(ay[1]-ay[0])/(ty[1]-ty[0]),0]]); W1_[:,2]=ax[0]-W1_[0,0]*tx[0],ay[0]-W1_[1,1]*ty[0]
    c0,Wt=cv2.findTransformECC(T*cv2.GaussianBlur(mk.astype(np.float32),(0,0),1.5),b_,W1_,cv2.MOTION_AFFINE,(3,400,1e-7),None,5); teile.append((b,Wt)); print('Teil Deckung %.4f'%c0)
bild=lambda V,Z,fl: np.max([cv2.warpAffine(b,W@V,((x1-x0)*Z,(y1-y0)*Z),flags=fl|cv2.WARP_INVERSE_MAP) for b,W in teile],0).clip(0,1)
P=bild(np.eye(3,dtype=np.float32),k,cv2.INTER_LINEAR); p=cv2.resize(P,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA); m=np.zeros(I.shape,np.float32); m[y0:y1,x0:x1]=p
np.save('printmask_front.npy',m); np.save('printmask_back.npy',m*0)
Z=6; D=bild(np.float32([[k/Z,0,.5*k/Z-.5],[0,k/Z,.5*k/Z-.5],[0,0,1]]),Z,cv2.INTER_CUBIC); D=np.clip((D-.5)*1.35+.5,0,1)
r=np.random.default_rng(3); n=cv2.GaussianBlur(r.normal(0,1,D.shape).astype(np.float32),(0,0),1.6); n/=n.std(); n2=cv2.GaussianBlur(r.normal(0,1,D.shape).astype(np.float32),(0,0),6); n2/=n2.std(); C=np.float32([246,246,247])[None,None]*(1+.006*(.5*n+.5*n2))[...,None]*np.interp(np.arange(D.shape[0]),[0,.35*D.shape[0],D.shape[0]],[.975,1.0,1.045])[:,None,None]
cv2.imwrite('decal_front.png',np.dstack([C.clip(0,255)[...,::-1],D*255]).astype(np.uint8)); json.dump({'front':dict(x0=x0-.5,x1=x1-.5,y0=y0-.5,y1=y1-.5)},open('decal.json','w'))
V=np.hstack([T,P,np.abs(cv2.GaussianBlur(P,(0,0),2.2)-T)]); cv2.imwrite('dk.png',(V*255).astype(np.uint8)); print('Weiß im Foto',np.percentile(I[m>.98],[5,50,95]))
