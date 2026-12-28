# Logo aus dem Vorderfoto nehmen und die (im Katalog fehlende) Rückseite bauen: gleiche Form, eigener Faltenwurf, Hals geschlossen
import numpy as np, cv2
from PIL import Image
from scipy.interpolate import griddata, PchipInterpolator as PC
from scipy.spatial import cKDTree
I=np.array(Image.open('front.png').convert('RGB')).astype(np.float32); al=np.array(Image.open('front_rgba.png').split()[-1]); a=al>127; H,W=a.shape; 
_q=open('form.py').read(); exec(_q[:_q.index('# ---- Raster')])   # Kanten und Hilfsfunktionen
_yu,_yo=F['hem'][0,1],F['AL'][1]; _kx=(536-F['AL'][0])/214.; MAP=lambda P: [(536+(x-536)*_kx,float(np.interp(y,[84,338,884],[84,_yo,_yu]))) for x,y in P]; _my=lambda y: float(np.interp(y,[84,338,884],[84,_yo,_yu]))   # Faltenlage von Folie 14 auf diesen Schnitt übertragen
g=cv2.GaussianBlur(I.mean(-1),(0,0),0.8); gw=cv2.GaussianBlur(I.mean(-1),(0,0),3.5); du=np.clip((8.5-gw)/4,0,1); g=g*(1-du)+gw*du; lg=np.log(np.maximum(g,6.0)); from scipy.ndimage import distance_transform_edt as _edt; _i=_edt(cv2.erode(a.astype(np.uint8),np.ones((7,7)))==0,return_distances=False,return_indices=True); lg=lg[_i[0],_i[1]]; P=np.load('printmask_front.npy'); pm=cv2.dilate((P>0.04).astype(np.uint8),cv2.getStructuringElement(2,(9,9)))>0; ok=a&~pm&(cv2.erode(a.astype(np.uint8),np.ones((5,5)))>0)
def tief(L,w,qs):
    w=w.astype(np.float32); R=None
    for q in qs: s=cv2.GaussianBlur(w,(0,0),q); v=cv2.GaussianBlur(L*w,(0,0),q)/np.maximum(s,1e-4); k=np.clip((s-0.03)/0.3,0,1); R=v if R is None else R*(1-k)+v*k
    return R.astype(np.float32)
r=np.random.default_rng(5); no=lambda s: (lambda z:z/z.std())(cv2.GaussianBlur(r.normal(0,1,(H,W)).astype(np.float32),(0,0),s))
Q=0.016*no(0.8)+0.012*no(2.2)+0.010*no(9); np.save('quilt.npy',np.repeat(Q[...,None],3,2).astype(np.float32))   # glatter Jersey: nur feines Korn
m=np.clip(cv2.GaussianBlur(pm.astype(np.float32),(0,0),2.5)*1.6,0,1); leer=lg*(1-m)+tief(lg,ok,(40,16))*m
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); hals=(((xx-c/2)/149.)**2+((yy-66)/127.)**2<1)
halsw=(((xx-c/2)/168.)**2+((yy-66)/145.)**2<1); w=ok&~halsw; T=tief(leer,w,(60,30,14)); gl=cv2.GaussianBlur(hals.astype(np.float32),(0,0),6); b=leer*(1-gl)+T*gl
f16=np.load('../tee/form.npz'); f14=np.load('form.npz'); q16=np.array(Image.open('../tee/back_leer.png').convert('L')).astype(np.float32); l16=np.log(np.maximum(q16,3)); band=cv2.GaussianBlur(l16,(0,0),5)-cv2.GaussianBlur(l16,(0,0),40)
ob=np.clip((620-np.arange(l16.shape[0],dtype=np.float32))/160,0,1)[:,None]; band=band*(1-ob)+(cv2.GaussianBlur(l16,(0,0),15)-cv2.GaussianBlur(l16,(0,0),50))*ob
P1=f14['rumpf_h_Ph']; P2=f16['rumpf_h_Ph']; k=np.s_[::4,::4]; z=np.stack([griddata(P1[k].reshape(-1,2),P2[k].reshape(-1,2)[:,i],(xx,yy),method='linear') for i in (0,1)],-1).astype(np.float32); inn=np.isfinite(z[...,0]); z=np.where(np.isfinite(z),z,0); fal=cv2.remap(band,z[...,0],z[...,1],cv2.INTER_LINEAR)
M=np.float32([[-1,0,c],[0,1,0]]); sp=lambda A,**q: cv2.warpAffine(A.astype(np.float32),M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE,**q)
d=cv2.distanceTransform(np.pad(inn.astype(np.uint8),((0,400),(0,0)),mode='edge'),2,5)[:H]; ge=np.clip((d-8)/45,0,1); ge=ge*ge*(3-2*ge)*np.clip((yy-100)/50,0,1); ge=sp(ge); fal=sp(fal)
def falte(P,b0,am):   # weiche Falte entlang einer Kurve: Lichtkante, daneben Schattenseite
    P=np.array(P,float); t=np.linspace(0,1,len(P)); s=np.linspace(0,1,260); Q_=PC(t,P)(s); v0=np.c_[xx.ravel(),yy.ravel()]; dd,i=cKDTree(Q_).query(v0,workers=4); T_=np.gradient(Q_,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); v=v0-Q_[i]; sd=v[:,0]*T_[i,1]-v[:,1]*T_[i,0]; e=np.sin(np.pi*np.clip(s[i],0,1))**0.8*np.exp(-(np.maximum(dd-np.abs(sd),0)/14)**2); return (am*e*(np.exp(-0.5*(sd/b0)**2)-0.75*np.exp(-0.5*((sd-1.9*b0)/(1.25*b0))**2))).reshape(H,W)
_z=lambda x,y: (float(c-(((x-145.5)*1.06+164.)*2.4+139.5)),float(np.interp(y,[114.5,160,330],[126,170,346]))*2.4+65.5)   # Bildpunkte des Katalogfotos, gespiegelt wie das Rückenfoto vor dem Spiegeln
FZ=[(P_,b_*1.15,1.05*q_) for P_,b_,q_ in (   # enger Stoff: Zugfalten von den Achseln und quer über die Taille; Anfang an der Seitennaht auf Höhe der Fotofalten vorn
 ([(60,128),(74,122),(88,113),(100,104)],5,.13),([(61,140),(78,137),(95,128),(108,119)],6,.13),([(229,129),(214,122),(202,114),(192,106)],5,.14),([(228,142),(210,139),(195,131),(184,122)],6,.12),
 ([(66,194),(80,197),(97,198),(114,196)],6,.20),([(66,211),(84,217),(106,219),(132,215)],7,.27),([(220,199),(206,205),(188,208),(172,206)],6,.18),([(220,215),(203,223),(180,227),(154,223)],7,.28),
 ([(64,228),(76,235),(90,240),(103,241)],5,.17),([(222,238),(200,248),(172,253),(140,250)],8,.20),([(100,232),(126,236),(150,235),(170,231)],8,.12),
 ([(62,248),(88,260),(120,265),(150,263)],7,.30),([(223,261),(200,269),(172,273),(140,270)],7,.28),([(60,267),(84,281),(118,289),(162,289)],8,.22),([(225,272),(208,281),(184,286),(160,285)],6,.20),([(56,296),(80,304),(110,307),(136,304)],8,.15),([(100,317),(145,320),(200,314)],7,.13))]
fal=np.clip(sum(falte([_z(x_,y_) for x_,y_ in q[0]],*q[1:]) for q in FZ),-.42,.32)
rand=np.clip((yy-100)/50,0,1)*np.clip((_my(858)-yy)/22,0,1); ge=ge*rand; 
T0=tief(leer,ok,(60,45)); _me=float(np.median(T0[a])); T0=_me+.30*(.5*(T0+sp(T0))-_me); dl=tief(leer,ok,(60,45)); b=b-(dl-T0)*np.clip((yy-150)/80,0,1)*(1-.8*np.clip((np.abs(xx-c/2)-215)/40,0,1))   # Lichtverlauf des Fotos hinten nur schwach und seitengleich
b=np.maximum(b,_me-1.1)
b=b*(1-ge)+ge*(T0+fal+Q)
_sch=np.clip((np.abs(xx-c/2)-205)/50,0,1)*np.clip((_my(338)+25-yy)/40,0,1); _gl=cv2.GaussianBlur(b,(0,0),22); _hv=cv2.warpAffine((b-_gl).astype(np.float32),np.float32([[1,0,0],[0,1.25,-38]]),(W,H),borderMode=cv2.BORDER_REPLICATE); b=b*(1-_sch)+(_gl+.45*cv2.GaussianBlur(_hv,(0,0),2.2))*_sch
b=np.where(~a&~hals,T,b); bb=np.clip(np.exp(sp(b)),0,255); ba=sp(np.where(hals&(yy>64)&(yy<196),255,al)).clip(0,255)
Image.fromarray(np.repeat(np.exp(leer)[...,None],3,2).clip(0,255).astype(np.uint8)).save('front_leer.png'); bb=np.repeat(bb[...,None],3,2).astype(np.uint8); Image.fromarray(bb).save('back.png'); Image.fromarray(np.dstack([bb,ba.astype(np.uint8)])).save('back_rgba.png')
h_=lambda n: np.array(Image.open(n).convert('RGB')); o=np.hstack([h_('front_leer.png'),h_('back.png')]); Image.fromarray((255*(o/255.)**.45).astype(np.uint8)).save('b2.png')
