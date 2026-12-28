# Logo aus dem Vorderfoto nehmen; Rückseite (im Katalog nicht gezeigt): gleiche Form, eigener ruhiger Faltenwurf, an den Seiten auf Höhe der vorderen Falten
import numpy as np, cv2
from PIL import Image
from scipy.interpolate import PchipInterpolator as PC
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt as edt
I=np.array(Image.open('front.png').convert('RGB')).astype(np.float32).mean(-1); al=np.array(Image.open('front_rgba.png').split()[-1]); a=al>127; H,W=a.shape
lg=np.log(np.maximum(I,3.)); ix=edt(cv2.erode(a.astype(np.uint8),np.ones((7,7)))==0,return_distances=False,return_indices=True); lg=lg[ix[0],ix[1]]
P=np.load('printmask_front.npy'); pm=cv2.dilate((P>.04).astype(np.uint8),cv2.getStructuringElement(2,(7,7)))>0
def tief(L,w,qs):
    w=w.astype(np.float32); R=None
    for q in qs: s=cv2.GaussianBlur(w,(0,0),q); v=cv2.GaussianBlur((L*w).astype(np.float32),(0,0),q)/np.maximum(s,1e-4); k=np.clip((s-.03)/.3,0,1); R=v if R is None else R*(1-k)+v*k
    return R.astype(np.float32)
m=np.clip(cv2.GaussianBlur(pm.astype(np.float32),(0,0),2.5)*1.6,0,1); leer=lg*(1-m)+tief(lg,~pm&a,(40,16))*m
np.save('front_leer.npy',leer.astype(np.float32)); Image.fromarray(np.repeat(np.exp(leer)[...,None],3,2).clip(0,255).astype(np.uint8)).save('front_leer.png')
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); S,tx,ty=2.4,292.,66.; med=float(np.median(leer[a])); r=np.random.default_rng(5); no=lambda s: (lambda z:z/z.std())(cv2.GaussianBlur(r.normal(0,1,(H,W)).astype(np.float32),(0,0),s))
np.save('quilt.npy',np.repeat((.016*no(.8)+.012*no(2.2)+.008*no(9))[...,None],3,2).astype(np.float32))   # glatter Jersey: nur feines Korn
def falte(P,b0,am):   # weiche Falte entlang einer Kurve: Lichtkante oben, darunter Schattenseite. Punkte in Bildpixeln, x von der linken Kante des Rückens gesehen
    P=np.array(P,float)*S+[tx,ty]; t=np.linspace(0,1,len(P)); s=np.linspace(0,1,260); Q=PC(t,P)(s); dd,i=cKDTree(Q).query(np.c_[xx.ravel(),yy.ravel()],workers=4); T=np.gradient(Q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); v=np.c_[xx.ravel(),yy.ravel()]-Q[i]; sd=v[:,1]*T[i,0]-v[:,0]*T[i,1]; st=s[i]
    b=b0*S/2.4*(.55+.85*st); u=sd/b; e=np.clip(st/.42,0,1)**1.3*np.clip((1-st)/.75,0,1)**.8*np.exp(-(np.maximum(dd-np.abs(sd),0)/16)**2)   # am Zugpunkt schmal, zur Mitte breiter; dunkle Seite oben scharf, unten weich
    return (am*e*(.75*np.exp(-.5*((u+.85)/.75)**2)-1.15*np.exp(-.5*np.where(u<.45,(u-.45)/.42,(u-.45)/1.25)**2))).reshape(H,W)
R=lambda P: [(200.2-x,y) for x,y in P]
FZ=[([(5,132),(24,139),(44,149),(64,165)],7,.19),(R([(6,146),(24,152),(44,163),(60,180)]),8,.17),([(58,58),(74,74),(92,82),(112,84)],12,.13),(R([(52,72),(66,88),(82,99),(100,104)]),13,.12),([(46,96),(66,112),(90,122),(116,124)],13,.11),
 ([(18,213),(40,221),(66,232),(96,240)],9,.34),(R([(18,218),(40,229),(62,243),(82,262)]),9,.30),([(16,232),(36,247),(60,262),(80,284)],10,.22),
 ([(15,257),(44,270),(80,279),(118,277)],10,.34),(R([(14,266),(46,280),(84,288),(112,285)]),10,.24),([(9,300),(40,306),(74,317),(104,318)],12,.13),(R([(10,306),(50,311),(88,325)]),12,.12)]
fal=np.clip(sum(falte(*q) for q in FZ),-.62,.42); ax=np.abs(xx-(100.1*S+tx))/(S*100)
b=med+fal-.16*np.exp(-.5*((yy-(232*S+ty))/(46*S))**2)*(1-ax*.5)+.10*np.exp(-.5*((yy-(80*S+ty))/(34*S))**2)*np.exp(-.5*((ax-.42)/.22)**2)-.045*np.exp(-.5*((xx-(100.1*S+tx))/(9*S))**2)*np.exp(-.5*((yy-(150*S+ty))/(60*S))**2)
c=2*(100.1*S+tx-.5); M=np.float32([[-1,0,c],[0,1,0]]); bb=np.exp(b).clip(0,255); ba=cv2.warpAffine(al.astype(np.float32),M,(W,H)).clip(0,255)
bb=np.repeat(bb[...,None],3,2).astype(np.uint8); Image.fromarray(bb).save('back.png'); Image.fromarray(np.dstack([bb,ba.astype(np.uint8)])).save('back_rgba.png'); np.save('back.npy',b.astype(np.float32)); print('Median',med)
