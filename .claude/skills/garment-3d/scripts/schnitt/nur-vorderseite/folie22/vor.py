# Folie 22: kleines Katalogbild (327x360) vierfach vergrößern, Hintergrund und dunklen Umriss abtrennen, auf die Arbeitsfläche legen (2,4 px je Bildpixel).
# front.png ist wie bei Folie 53 kontrastverstärkt (G); textur.py nimmt das am Ende zurück. Koordinaten E: Bildpixel, Kante der ersten Spalte = 0.
import cv2,numpy as np,json
from PIL import Image
from scipy.ndimage import binary_fill_holes,label,gaussian_filter
S_,tx,ty=2.4,140.0,66.0; G,M0,M1=4.5,238.,60.; W,H=1088,1024; Z=4
a=np.array(Image.open('../alle/22_9.png').convert('RGB')).astype(np.float32); g=a.mean(-1)
gz=cv2.resize(g,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC)
# Umriss von Hand auf dem Raster abgelesen (Bildpixel), rastet quer zur Linie auf den dunklen Freistellstrich ein
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import map_coordinates
KA=dict(shL=[(48.5,39.7),(54,36.8),(60,34),(70,30),(80,25),(90,19.5),(100,14.5),(111,9.0)],
 shR=[(216.5,8.0),(220,10),(230,15),(240,20),(250,26),(260,30.8),(270,35),(278.5,39.3)],
 outL=[(48.5,39.7),(45,43),(40,48),(35,53),(30,60.5),(27,67),(24.5,73),(22.5,80),(21.3,88),(20.5,95),(20,104),(19.3,110),(18.2,117),(16.8,124),(15,132),(13,141),(11.8,149),(11,157),(10.3,165),(9.7,173),(9,180),(7.5,186),(5.5,195),(4.3,205),(3.2,214),(2.2,222),(1.5,230),(.8,240),(.7,250),(1.1,258),(2,268),(2.5,275),(3,285),(3.2,292),(4,300),(4.6,310),(4.6,320),(5,330),(5.3,340),(5.2,346),(5.3,349.6)],
 outR=[(278.5,39.3),(285.5,44),(291,49.5),(296,56),(300,63),(303.5,71),(306,79),(307.3,86),(307.8,92),(308,100),(308.4,110),(309.5,118),(311.3,126),(313.5,134),(315.2,142),(316.3,150),(316.5,160),(317.3,170),(318.5,178),(320.5,186),(322.5,195),(324,205),(325,215),(325.8,225),(326.2,235),(326.2,245),(325.8,255),(325,265),(323.9,275),(323.6,285),(323.2,295),(322.3,305),(321.7,315),(321,325),(320.3,335),(319.8,343),(318.6,349.8)],
 inL=[(67.5,159),(66.5,161),(64.5,167),(62.5,175),(61,183),(59,190),(57.2,198),(56.8,202),(56,206),(55,212),(54,222),(53.7,230),(53,238),(52,246),(50.5,255),(49,262),(46.8,268),(45.2,276),(43.5,284),(42,292),(41,300),(40.3,310),(40,318),(38.6,324),(38.8,328),(39.8,335),(39.9,343)],
 inR=[(260,157),(262,163),(264.5,171),(267,180),(269,190),(271,198),(271.2,206),(272,212),(272.3,220),(273.3,230),(274.2,240),(275,248),(276.3,256),(278,264),(280,273),(281.3,281),(282.5,288),(284,296),(284.8,304),(285.2,312),(284.8,320),(285.8,326),(285.2,334),(284,343.8)],
 sideL=[(61.5,344),(62,338),(63,330),(64.5,320),(66,310),(67.7,300),(68.7,292),(70,284),(71.5,276),(73.5,268),(74.3,260),(74.3,250),(75.5,240),(76.8,230),(77.8,220),(78,210),(77.2,200),(76,190),(74.5,180),(72,172),(70,164),(67.8,159)],
 sideR=[(261,345),(261.2,340),(260.8,334),(259.8,325),(258.6,315),(257.3,305),(256,295),(255,285),(253.5,277),(252,269),(251.2,260),(251,250),(250.5,240),(249.7,230),(249,220),(248.7,210),(249.2,202),(250.2,195),(251.5,186),(253.5,177),(255.5,169),(257.5,163),(259.5,157)],
 hem=[(61.5,344),(62.5,346.5),(66,349),(72,351),(80,352.8),(90,354.5),(100,355.6),(110,356.6),(120,357.4),(130,358),(145,358.7),(163,359),(180,358.8),(190,358.4),(200,357.8),(210,357),(220,356),(230,354.7),(240,352.8),(247,350.8),(253,349.3),(259,347.2),(261,345)])
_gs=cv2.GaussianBlur(gz,(0,0),2.0); KN={}
for k,P in KA.items():
    P=np.array(P,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; n=int(t[-1]*2); q=PC(t,P)(np.linspace(0,t[-1],n)); q[1:-1]=np.stack([gaussian_filter(q[:,c],3,mode='nearest') for c in (0,1)],1)[1:-1]; T_=np.gradient(q,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); N_=np.c_[-T_[:,1],T_[:,0]]; o=np.arange(-2,2.01,.125)
    v=np.array([map_coordinates(_gs,[(q[:,1]+N_[:,1]*d)*Z-.5,(q[:,0]+N_[:,0]*d)*Z-.5],order=1,mode='nearest') for d in o])+4*o[:,None]**2; v=gaussian_filter(v,(0,3)); s_=gaussian_filter(o[v.argmin(0)],4,mode='nearest')*np.clip(np.minimum(np.arange(n),n-1-np.arange(n))/8.,0,1); print(k,'eingerastet px %.2f größte %.2f'%(s_.mean(),np.abs(s_).max())); KN[k]=q+N_*s_[:,None]
np.savez('kanten.npz',**KN)
_AL,_AR=(68.3,126),(258,125); _hals=[(111,9),(121,4.5),(125,1),(135,1.8),(145,2.7),(155,3.4),(165,3.6),(175,3.3),(185,2.2),(195,1.1),(203,1),(209,3.2),(216.5,8)]
_u=[KN['shL'],_hals,KN['shR'],KN['outR'],[(309,347.7),(300,345.8),(292,344.6)],KN['inR'][::-1],KN['sideR'][::-1],KN['hem'][::-1],KN['sideL'],KN['inL'],[(30,344.3),(20,346),(12,347.8)],KN['outL'][::-1]]
m=np.zeros(gz.shape,np.uint8); cv2.fillPoly(m,[np.round((np.vstack(_u)*Z-.5)*16).astype(np.int32)],1,shift=4); m=m>0
fl=cv2.distanceTransform(np.pad(m,1).astype(np.uint8),2,5)[1:-1,1:-1]; fl=fl>np.where(np.arange(fl.shape[0])[:,None]>349*4,13,np.where(np.arange(fl.shape[0])[:,None]<14*4,8,10))   # dunkler Umriss liegt im Bild: nur Pixel weiter innen zählen
ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros(ix.max()+1,np.float32); lut[ix[yy,xx]]=gz[yy,xx]; f=np.where(fl,gz,lut[ix]); f=f*fl+cv2.GaussianBlur(f,(0,0),3)*(~fl)
lx0,ly0,lx1,ly1=79.5,79.5,122.5,107.5; P=np.zeros(gz.shape,np.float32); P[int(ly0*Z):int(ly1*Z),int(lx0*Z):int(lx1*Z)]=1
# JPEG-Blöcke in ruhigen Flächen glätten, Kanten bleiben
f=cv2.GaussianBlur(cv2.bilateralFilter(f.astype(np.float32),13,6,5),(0,0),2.4)
E=M1*np.power(np.maximum(f,1)/M0,G); s=S_/Z
def lege(q,ks=1): return cv2.warpAffine(q,np.float32([[s*ks,0,(tx+.5*s)*ks-.5],[0,s*ks,(ty+.5*s)*ks-.5]]),(W*ks,H*ks),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
R=lege(E).clip(0,255)[...,None].repeat(3,2); A=lege(cv2.GaussianBlur(m.astype(np.float32),(0,0),1.)).clip(0,1); A[:int(ty)]=0; A[int(ty+360*S_):]=0
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(E,2).astype(np.float32))
K=lege(gz).clip(0,255); A=A.copy(); A[:,:int(tx)]=0; A[:,int(tx+327*S_)+1:]=0; cv2.imwrite('katalog-vorn.png',(K*A+110*(1-A)).astype(np.uint8)[...,None].repeat(3,2))
np.save('printmask_front.npy',lege(P).clip(0,1)); np.save('printmask_back.npy',np.zeros((H,W),np.float32)); json.dump(dict(s=S_,tx=tx,ty=ty,G=G,weiss=M0),open('lage.json','w'))
q=f[fl]; print('Stoff p5,25,50,75,95',np.percentile(q,[5,25,50,75,95]))
cv2.imwrite('fvm.png',m.astype(np.uint8)*255)
# Vergleichsfoto fürs Auge: freigestellt, vierfach
cv2.imwrite('fv.png',np.clip(gz*m+255*(1-m),0,255).astype(np.uint8)[...,None].repeat(3,2))
b=cv2.resize(np.clip(gz,0,255).astype(np.uint8),None,fx=1,fy=1)[...,None].repeat(3,2).copy(); c,_=cv2.findContours(m.astype(np.uint8),0,1); cv2.drawContours(b,c,-1,(0,0,255),1); cv2.imwrite('kont.png',b); cv2.imwrite('fk.png',np.clip(R,0,255))
# Logo: gleiches Motiv wie Folie 53 (dort viel größer abgebildet), Lage und Größe aus diesem Foto
q=cv2.imread('../sh53/decal_front.png',-1); yy,xx=np.where(q[...,3]>60); x0,x1,y0,y1=xx.min(),xx.max()+1,yy.min(),yy.max()+1; cv2.imwrite('decal_front.png',q)
BX=(81.8,120.2,81.6,105.6); kx=(BX[1]-BX[0])/(x1-x0); ky=(BX[3]-BX[2])/(y1-y0); print('Logo Maßstab x/y',kx/ky)
X0_,Y0_=BX[0]-x0*kx,BX[2]-y0*ky; T=lambda v,t: v*S_+t-.5
json.dump(dict(front=dict(x0=T(X0_,tx),x1=T(X0_+q.shape[1]*kx,tx),y0=T(Y0_,ty),y1=T(Y0_+q.shape[0]*ky,ty))),open('decal.json','w'))
