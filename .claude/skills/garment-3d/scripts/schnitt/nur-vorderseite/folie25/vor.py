# Folie 25: kleines Katalogbild (199x356) vierfach vergrößern, Hintergrund und dunklen Umriss abtrennen, auf die Arbeitsfläche legen (2,4 px je Bildpixel).
# front.png ist wie bei Folie 53 kontrastverstärkt (G); textur.py nimmt das am Ende zurück. Koordinaten E: Bildpixel, Kante der ersten Spalte = 0.
import cv2,numpy as np,json
from PIL import Image
from scipy.ndimage import binary_fill_holes,label,gaussian_filter
S_,tx,ty=2.4,292.0,66.0; G,M0,M1=4.5,238.,60.; W,H=1088,1024; Z=4
a=np.array(Image.open('../alle/25_9.png').convert('RGB')).astype(np.float32); g=a.mean(-1)
gz=cv2.resize(g,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC)
# Umriss von Hand auf dem Raster abgelesen (Bildpixel), rastet quer zur Linie auf den dunklen Freistellstrich ein
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import map_coordinates
KA=dict(shL=[(7,24.5),(10,22.6),(15,21.2),(20,18.5),(30,13.2),(40,9),(50,4.2),(57,.7)],
 shR=[(143,.4),(146,1.2),(150,4),(160,8.3),(170,12.5),(180,17.5),(186,20),(191,21.2),(193.5,23.2)],
 armL=[(7,24.5),(6.8,28),(7.3,33),(8,40),(8,50),(7.8,57),(6.6,65),(5.1,73),(3.7,80),(2,90),(.8,96),(.5,101),(1.5,107),(3.5,113),(5,119),(5.4,124),(4.5,128),(3.7,131)],
 armR=[(193.5,23.2),(193.2,28),(192,33),(191.4,40),(191.2,50),(191.2,57),(192,64),(194,73),(195.5,80),(197,88),(198.2,95),(198.6,101),(198,107),(196,112),(194.8,117),(194.5,122),(195.5,127),(196.3,130.5)],
 sideL=[(3.7,131),(4.6,136),(6,142),(8,150),(10.2,160),(12.6,170),(14.3,180),(15.7,190),(17,200),(18,208),(19,214),(17.5,219),(15.8,224),(15.5,230),(16.7,235),(16.6,243),(16.5,248),(15,253),(15,258),(15.7,262),(14.5,268),(13,274),(12.5,280),(10.5,290),(8.5,300),(6.5,312),(5,322),(3.7,330),(3.2,337),(2.8,340)],
 sideR=[(196.3,130.5),(195.5,136),(194,142),(192,151),(190,160),(188,169),(186.2,178),(185,187),(183.7,197),(182.8,205),(181.6,212),(183,219),(184.5,226),(184.4,233),(183.6,240),(183.5,247),(185.5,253),(185.5,257),(184.3,261),(185.5,267),(187.5,273),(187.7,279),(189,287),(190.5,295),(192,305),(193.5,316),(195,326),(196.4,333),(196.5,340)],
 hem=[(2.8,340),(5,343),(10,346.3),(20,349.3),(30,350.8),(40,352),(50,353.3),(60,354.2),(70,354.8),(80,355.2),(100,355.4),(120,355),(130,354.6),(140,353.7),(150,352.7),(160,351.4),(170,350.3),(180,348.3),(190,345),(195,342),(196.5,340)])
_gs=cv2.GaussianBlur(gz,(0,0),2.0); KN={}
for k,P in KA.items():
    P=np.array(P,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; n=int(t[-1]*2); q=PC(t,P)(np.linspace(0,t[-1],n)); q[1:-1]=np.stack([gaussian_filter(q[:,c],3,mode='nearest') for c in (0,1)],1)[1:-1]; T_=np.gradient(q,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); N_=np.c_[-T_[:,1],T_[:,0]]; o=np.arange(-2,2.01,.125)
    v=np.array([map_coordinates(_gs,[(q[:,1]+N_[:,1]*d)*Z-.5,(q[:,0]+N_[:,0]*d)*Z-.5],order=1,mode='nearest') for d in o])+4*o[:,None]**2; v=gaussian_filter(v,(0,3)); s_=gaussian_filter(o[v.argmin(0)],4,mode='nearest')*np.clip(np.minimum(np.arange(n),n-1-np.arange(n))/8.,0,1); print(k,'eingerastet px %.2f größte %.2f'%(s_.mean(),np.abs(s_).max())); KN[k]=q+N_*s_[:,None]
np.savez('kanten.npz',**KN)
_hals=[(57,.7),(62,2.6),(70,5.4),(80,7.6),(90,8.7),(100,9),(110,8.7),(120,7.6),(130,5.1),(138,2.2),(143,.4)]
_u=[KN['shL'],_hals,KN['shR'],KN['armR'],KN['sideR'],KN['hem'][::-1],KN['sideL'][::-1],KN['armL'][::-1]]
m=np.zeros(gz.shape,np.uint8); cv2.fillPoly(m,[np.round((np.vstack(_u)*Z-.5)*16).astype(np.int32)],1,shift=4); m=m>0
fl=cv2.distanceTransform(np.pad(m,1).astype(np.uint8),2,5)[1:-1,1:-1]; fl=fl>np.where(np.arange(fl.shape[0])[:,None]>335*4,11,np.where(np.arange(fl.shape[0])[:,None]<14*4,7,10))   # dunkler Umriss liegt im Bild: nur Pixel weiter innen zählen
ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros(ix.max()+1,np.float32); lut[ix[yy,xx]]=gz[yy,xx]; f=np.where(fl,gz,lut[ix]); f=f*fl+cv2.GaussianBlur(f,(0,0),3)*(~fl)
lx0,ly0,lx1,ly1=30.5,78.5,75.5,107; P=np.zeros(gz.shape,np.float32); P[int(ly0*Z):int(ly1*Z),int(lx0*Z):int(lx1*Z)]=1
# JPEG-Blöcke in ruhigen Flächen glätten, Kanten bleiben
f=cv2.GaussianBlur(cv2.bilateralFilter(f.astype(np.float32),13,6,5),(0,0),2.4)
E=M1*np.power(np.maximum(f,1)/M0,G); s=S_/Z
def lege(q,ks=1): return cv2.warpAffine(q,np.float32([[s*ks,0,(tx+.5*s)*ks-.5],[0,s*ks,(ty+.5*s)*ks-.5]]),(W*ks,H*ks),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
R=lege(E).clip(0,255)[...,None].repeat(3,2); A=lege(cv2.GaussianBlur(m.astype(np.float32),(0,0),1.)).clip(0,1); A[:int(ty)]=0; A[int(ty+356*S_):]=0
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(E,2).astype(np.float32))
K=lege(gz).clip(0,255); A=A.copy(); A[:,:int(tx)]=0; A[:,int(tx+199*S_)+1:]=0; cv2.imwrite('katalog-vorn.png',(K*A+110*(1-A)).astype(np.uint8)[...,None].repeat(3,2))
np.save('printmask_front.npy',lege(P).clip(0,1)); np.save('printmask_back.npy',np.zeros((H,W),np.float32)); json.dump(dict(s=S_,tx=tx,ty=ty,G=G,weiss=M0),open('lage.json','w'))
q=f[fl]; print('Stoff p5,25,50,75,95',np.percentile(q,[5,25,50,75,95]))
cv2.imwrite('fvm.png',m.astype(np.uint8)*255)
# Vergleichsfoto fürs Auge: freigestellt, vierfach
cv2.imwrite('fv.png',np.clip(gz*m+255*(1-m),0,255).astype(np.uint8)[...,None].repeat(3,2))
b=cv2.resize(np.clip(gz,0,255).astype(np.uint8),None,fx=1,fy=1)[...,None].repeat(3,2).copy(); c,_=cv2.findContours(m.astype(np.uint8),0,1); cv2.drawContours(b,c,-1,(0,0,255),1); cv2.imwrite('kont.png',b); cv2.imwrite('fk.png',np.clip(R,0,255))
# Logo: gleiches Motiv wie Folie 53 (dort viel größer abgebildet), Lage und Größe aus diesem Foto
q=cv2.imread('../sh53/decal_front.png',-1); yy,xx=np.where(q[...,3]>60); x0,x1,y0,y1=xx.min(),xx.max()+1,yy.min(),yy.max()+1; cv2.imwrite('decal_front.png',q)
BX=(33.2,72.9,80.8,104.2); kx=(BX[1]-BX[0])/(x1-x0); ky=(BX[3]-BX[2])/(y1-y0); print('Logo Maßstab x/y',kx/ky)
X0_,Y0_=BX[0]-x0*kx,BX[2]-y0*ky; T=lambda v,t: v*S_+t-.5
json.dump(dict(front=dict(x0=T(X0_,tx),x1=T(X0_+q.shape[1]*kx,tx),y0=T(Y0_,ty),y1=T(Y0_+q.shape[0]*ky,ty))),open('decal.json','w'))
