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
Q=0.027*no(0.8)+0.012*no(2.2)+0.006*no(9); np.save('quilt.npy',np.repeat(Q[...,None],3,2).astype(np.float32))   # glatter Jersey: nur feines Korn
m=np.clip(cv2.GaussianBlur(pm.astype(np.float32),(0,0),2.5)*1.6,0,1); leer=lg*(1-m)+tief(lg,ok,(40,16))*m
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); hals=np.load('hals.npy')>.05
halsw=cv2.dilate(hals.astype(np.uint8),np.ones((15,15)))>0; w=ok&~halsw; T=tief(leer,w,(60,30,14)); gl=cv2.GaussianBlur(hals.astype(np.float32),(0,0),6); b=leer*(1-gl)+T*gl
f16=np.load('../tee/form.npz'); f14=np.load('form.npz'); q16=np.array(Image.open('../tee/back_leer.png').convert('L')).astype(np.float32); l16=np.log(np.maximum(q16,3)); band=cv2.GaussianBlur(l16,(0,0),5)-cv2.GaussianBlur(l16,(0,0),40)
ob=np.clip((620-np.arange(l16.shape[0],dtype=np.float32))/160,0,1)[:,None]; band=band*(1-ob)+(cv2.GaussianBlur(l16,(0,0),15)-cv2.GaussianBlur(l16,(0,0),50))*ob
P1=f14['rumpf_h_Ph']; P2=f16['rumpf_h_Ph']; k=np.s_[::4,::4]; z=np.stack([griddata(P1[k].reshape(-1,2),P2[k].reshape(-1,2)[:,i],(xx,yy),method='linear') for i in (0,1)],-1).astype(np.float32); inn=np.isfinite(z[...,0]); z=np.where(np.isfinite(z),z,0); fal=cv2.remap(band,z[...,0],z[...,1],cv2.INTER_LINEAR)
M=np.float32([[-1,0,c],[0,1,0]]); sp=lambda A,**q: cv2.warpAffine(A.astype(np.float32),M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE,**q)
d=cv2.distanceTransform(np.pad(inn.astype(np.uint8),((0,400),(0,0)),mode='edge'),2,5)[:H]; ge=np.clip((d-8)/45,0,1); ge=ge*ge*(3-2*ge)*np.clip((yy-100)/50,0,1); ge=sp(ge); fal=sp(fal)
def falte(P,b0,am):   # weiche Falte entlang einer Kurve: Lichtkante, daneben Schattenseite
    P=np.array(P,float); t=np.linspace(0,1,len(P)); s=np.linspace(0,1,260); Q_=PC(t,P)(s); v0=np.c_[xx.ravel(),yy.ravel()]; dd,i=cKDTree(Q_).query(v0,workers=4); T_=np.gradient(Q_,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); v=v0-Q_[i]; sd=v[:,0]*T_[i,1]-v[:,1]*T_[i,0]; e=np.sin(np.pi*np.clip(s[i],0,1))**0.8*np.exp(-(np.maximum(dd-np.abs(sd),0)/14)**2); return (am*e*(np.exp(-0.5*(sd/b0)**2)-0.75*np.exp(-0.5*((sd-1.9*b0)/(1.25*b0))**2))).reshape(H,W)
FZ=[([(350,350),(410,424),(486,462),(556,462)],8,.30),([(720,354),(662,432),(592,484),(530,498)],9,.26),([(352,372),(396,448),(446,500)],6,.22),([(350,392),(384,500),(410,610),(424,720)],10,.42),([(720,388),(692,500),(664,610),(650,730)],10,.40),([(372,560),(378,650),(366,730)],10,.28),([(700,520),(696,620),(708,720)],10,.28),([(338,300),(372,336),(420,362)],6,.24),([(734,300),(700,340),(648,370)],6,.24),([(474,560),(484,660),(478,770)],13,.24),([(596,540),(588,650),(598,760)],13,.24)]
fal=(0.15+0.05*np.sin(xx/97.+yy/163.))*np.clip(fal*0.38*np.clip((yy-210)/120,0,1)+sum(falte(MAP(q[0]),*q[1:]) for q in FZ),-.45,.40); 
FS=[([(344,742),(400,768),(470,776),(540,762)],8,.36),([(728,716),(676,752),(610,770),(548,772)],8,.34),([(338,806),(420,822),(500,812)],7,.28),([(742,790),(690,816),(616,828),(560,820)],7,.30),([(420,846),(520,852),(620,846)],6,.18),([(352,700),(392,722),(440,726)],6,.22)]   # eigene Saumfalten hinten
rand=np.clip((yy-100)/50,0,1)*np.clip((_my(858)-yy)/22,0,1); ge=ge*rand; fal=fal*(1-np.clip((yy-_my(700))/60,0,1))+0.28*np.clip(sum(falte(MAP(q[0]),*q[1:]) for q in FS),-.4,.36)
b=b*(1-ge)+ge*(tief(leer,ok,(60,45))+fal+Q)
_sch=np.clip((np.abs(xx-c/2)-205)/50,0,1)*np.clip((_my(338)+25-yy)/40,0,1); _gl=cv2.GaussianBlur(b,(0,0),22); _hv=cv2.warpAffine((b-_gl).astype(np.float32),np.float32([[1,0,0],[0,1.25,-38]]),(W,H),borderMode=cv2.BORDER_REPLICATE); b=b*(1-_sch)+(_gl+.45*cv2.GaussianBlur(_hv,(0,0),2.2))*_sch
_ob=np.clip((_my(330)-yy)/70,0,1); _t2=tief(b,a&~halsw,(60,45)); _t2=.5*(_t2+sp(_t2)); b=b*(1-_ob)+(_t2+Q+.10*np.clip(b-cv2.GaussianBlur(b,(0,0),22),-.12,.12))*_ob   # Schulter hinten: kein Fleck aus dem Vorderfoto
b=np.where(~a&~hals,T,b); bb=np.clip(np.exp(sp(b)),0,255); ba=sp(np.where((np.abs(xx-c/2)<80)&(yy>NY)&(yy<230),255,al)).clip(0,255)
Image.fromarray(np.repeat(np.exp(leer)[...,None],3,2).clip(0,255).astype(np.uint8)).save('front_leer.png'); bb=np.repeat(bb[...,None],3,2).astype(np.uint8); Image.fromarray(bb).save('back.png'); Image.fromarray(np.dstack([bb,ba.astype(np.uint8)])).save('back_rgba.png')
h_=lambda n: np.array(Image.open(n).convert('RGB')); o=np.hstack([h_('front_leer.png'),h_('back.png')]); Image.fromarray((255*(o/255.)**.45).astype(np.uint8)).save('b2.png')

np.save('back2.npy',cv2.resize(bb[...,0].astype(np.float32),(2*W,2*H),interpolation=cv2.INTER_CUBIC))
