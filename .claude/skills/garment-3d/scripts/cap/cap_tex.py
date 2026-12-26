# Cap mit gebogenem Schirm (Folie 39): Texturen für Krone, Schirm und gestickten Helm-Patch.
# Navy aus dem Katalogfoto gemessen, Köperbindung, Nähte mit Doppel-Steppung, Steppreihen am Schirm,
# Stickerei aus dem freigestellten Katalogmotiv (Satinstich-Richtung je Farbfläche, leichte Wölbung).
import numpy as np, cv2, os, sys, json
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
G=json.load(open(D+'cap_geo.json'))            # Maße aus cap_geo.py (Umfang je Höhe, Schirmlängen)
MOTIV=sys.argv[1]
rng=np.random.default_rng(7)
_l=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); _s=lambda c: np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
NAVY=np.array([float(x) for x in os.environ.get('CAP_NAVY','24,29,46').split(',')])/255.

def twill(W,H,mm_per_px):
    y,x=np.mgrid[0:H,0:W].astype(np.float32)
    p=0.75/mm_per_px                                # Köpergrat ca. 0,75 mm
    t=0.5+0.5*np.sin(2*np.pi*(x+y*0.9)/p)
    n=cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),1.2); n/=n.std()
    slub=cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),6); slub/=slub.std()
    return t,n,slub

def stitches(d_across, s_along, w_mm, len_mm, gap_mm):
    """Steppstich: Linie im Abstand d_across (mm) = 0, Stichlänge/Abstand entlang s_along (mm)."""
    line=np.exp(-(d_across/(w_mm*0.5))**2)
    ph=np.mod(s_along,len_mm+gap_mm); seg=np.clip(np.minimum(ph,len_mm-ph)/0.35,0,1)*(ph<len_mm)
    return line*seg

# ---------- Krone: u = Umfangswinkel (Front Mitte u=0,5), v = Höhe s (0 unten, 1 oben)
W,H=4096,1024
v=(1-(np.arange(H)+0.5)/H)[:,None]*np.ones((1,W)); u=((np.arange(W)+0.5)/W)[None,:]*np.ones((H,1))
C=np.interp(v,np.array(G['s']),np.array(G['circ']))          # Umfang (m) je Höhe
ARC=np.interp(v,np.array(G['s']),np.array(G['arc']))         # Bogenlänge vom Rand (m)
mm_u=G['circ'][0]*1000/W; t,n,slub=twill(W,H,mm_u)
h=0.5+0.18*(t-0.5)+0.05*n
alb=np.ones((H,W,3))*NAVY*(1+0.035*slub[...,None]+0.02*n[...,None])
seam_h=np.zeros((H,W)); stitch=np.zeros((H,W))
for k in range(6):
    uk=np.mod(0.5+k/6,1.0); du=np.abs(np.mod(u-uk+0.5,1)-0.5); d=du*C*1000        # mm quer zur Naht
    seam_h+=np.exp(-(d/0.9)**2)
    s_al=ARC*1000
    for off in (-2.6,2.6):
        stitch=np.maximum(stitch,stitches(d-np.sign(off)*0-off,s_al,0.55,2.4,0.9))
top=v>0.93                                                     # unter dem Knopf keine Stiche
stitch[top]=0; seam_h=np.minimum(seam_h,1)
# Schweißband-Steppreihe rund um den Rand (ca. 8 mm über der Kante)
d_base=(ARC*1000-8.0); sb=stitches(d_base,u*C*1000,0.55,2.6,1.0); stitch=np.maximum(stitch,sb)
h=h-0.55*seam_h+0.35*stitch
alb=alb*(1-0.30*seam_h[...,None])*(1+0.22*stitch[...,None])
def normal_map(hh,strength):
    gx=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,0,1,ksize=3)/8
    N=np.dstack([-gx*strength,gy*strength,np.ones_like(gx)]); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    return ((N*0.5+0.5)*255).round().astype(np.uint8)
def save(name,a,hh,strength=6.0):
    Image.fromarray((np.clip(a,0,1)*255).round().astype(np.uint8)).save(D+name+'_alb.png')
    Image.fromarray(normal_map(hh,strength)).save(D+name+'_nrm.png')
save('crown',alb,h)

# ---------- Schirm: u = Winkel entlang der Ansatzkante, v = 0 Ansatz .. 1 Außenkante
W2,H2=2048,1024
v2=((np.arange(H2)+0.5)/H2)[:,None]*np.ones((1,W2)); u2=((np.arange(W2)+0.5)/W2)[None,:]*np.ones((H2,1))
L=np.interp(u2,np.array(G['bu']),np.array(G['bL']))         # Schirmlänge je u (m)
de=(1-v2)*L*1000                                            # mm bis Außenkante
along=u2*G['brim_edge_len']*1000
t2,n2,slub2=twill(W2,H2,G['brim_edge_len']*1000/W2)
st=np.zeros((H2,W2))
for k in range(int(os.environ.get('CAP_BRIM_ROWS','6'))):
    st=np.maximum(st,stitches(de-(4.0+k*5.5),along,0.55,2.6,1.0))
st*= (L*1000>de+6)                                          # nur auf dem Schirm, nicht am Ansatz
edge=np.exp(-(de/1.2)**2)
h2=0.5+0.18*(t2-0.5)+0.05*n2+0.35*st-0.25*edge
alb2=np.ones((H2,W2,3))*NAVY*(1+0.035*slub2[...,None]+0.02*n2[...,None])*(1+0.22*st[...,None])*(1-0.12*edge[...,None])
save('brim',alb2,h2)

# ---------- Stickerei-Patch aus dem Katalogmotiv
mot=Image.open(MOTIV).convert('RGBA'); a=np.array(mot); ys,xs=np.where(a[...,3]>20); mot=mot.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
PW=int(os.environ.get('CAP_PATCH_PX','2048')); PH=int(round(PW*mot.size[1]/mot.size[0]))
M=np.array(mot.resize((PW,PH),Image.LANCZOS)).astype(np.float32)/255.
rgb,al=M[...,:3],M[...,3]
# Farbflächen trennen (k-means auf der Motivpalette), je Fläche eigene Stichrichtung
px=rgb[al>0.5].reshape(-1,3); Z=np.float32(px); crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5)
K=int(os.environ.get('CAP_COLORS','4')); _,lab,cen=cv2.kmeans(Z,K,None,crit,3,cv2.KMEANS_PP_CENTERS)
full=np.full(al.shape,-1); full[al>0.5]=lab.ravel()
yy,xx=np.mgrid[0:PH,0:PW].astype(np.float32); hh=np.zeros_like(al); lines=np.zeros_like(al)
mm_p=float(os.environ.get('CAP_PATCH_MM','95'))/PW        # mm pro Patch-Pixel
angs=[35,-40,80,10,60,-15]
for k in range(K):
    m=(full==k).astype(np.uint8)
    if m.sum()==0: continue
    dist=cv2.distanceTransform(m,cv2.DIST_L2,3)*mm_p           # mm zum Flächenrand
    dome=np.clip(dist/0.8,0,1)**0.5                             # Satinstich wölbt sich leicht
    th=np.radians(angs[k%len(angs)]); r=(xx*np.cos(th)+yy*np.sin(th))*mm_p
    ln=0.5+0.5*np.cos(2*np.pi*r/0.38)                           # Fadenabstand ca. 0,38 mm
    hh+=m*(0.55*dome+0.12*ln); lines+=m*ln
edges=cv2.Canny((np.clip(rgb,0,1)*255).astype(np.uint8),40,90)>0
hh=np.where(cv2.dilate(edges.astype(np.uint8),np.ones((3,3),np.uint8))>0,hh*0.55,hh)   # Stichkanten zwischen Farben
rgbE=rgb*(0.86+0.20*lines[...,None])                            # Fadenglanz quer zur Stichrichtung
Image.fromarray((np.dstack([np.clip(rgbE,0,1),al])*255).round().astype(np.uint8),'RGBA').save(D+'patch_alb.png')
Image.fromarray(normal_map(np.clip(0.3+0.7*hh,0,1)*al,5.0)).save(D+'patch_nrm.png')
print('Texturen: Krone',W,'x',H,'(%.2f mm/px)'%mm_u,'Schirm',W2,'x',H2,'Patch',PW,'x',PH,'Farben',K)
