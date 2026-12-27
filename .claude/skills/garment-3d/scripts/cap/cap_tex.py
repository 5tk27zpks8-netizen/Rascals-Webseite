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
NAVY=np.array([float(x) for x in os.environ.get('CAP_NAVY','31,37,52').split(',')])/255.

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
W,H=4096,1280
v=(1-(np.arange(H)+0.5)/H)[:,None]*np.ones((1,W)); u=((np.arange(W)+0.5)/W)[None,:]*np.ones((H,1))
ARC=v*G['arc'][-1]; v=np.interp(ARC,np.array(G['arc']),np.array(G['s']))     # Textur laeuft nach Bogenlaenge, gleicher Stoffmassstab bis zum Knopf
C=np.interp(v,np.array(G['s']),np.array(G['circ']))          # Umfang (m) je Höhe
mm_u=G['circ'][0]*1000/W; _t,_n,_sl=twill(2048,2048,0.15)
_k=np.floor(u*6); _x=((u*6-_k-0.5)/6*C*1000+61+37*_k)/0.15; _y=(ARC*1000)/0.15       # je Panel eigener Fadenlauf in mm
t,n,slub=[cv2.remap(q.astype(np.float32),_x.astype(np.float32),_y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT) for q in (_t,_n,_sl)]
h=0.5+0.18*(t-0.5)+0.05*n
alb=np.ones((H,W,3))*NAVY*(1+0.012*slub[...,None]+0.02*n[...,None])
seam_h=np.zeros((H,W)); stitch=np.zeros((H,W))
for k in range(6):
    uk=np.mod(0.5+k/6,1.0); du=np.abs(np.mod(u-uk+0.5,1)-0.5); d=du*C*1000        # mm quer zur Naht
    seam_h+=np.exp(-(d/0.9)**2)
    s_al=ARC*1000
    for off in (-2.6,2.6):
        stitch=np.maximum(stitch,stitches(d-np.sign(off)*0-off,s_al,0.55,2.4,0.9))
top=v>0.9975                                                     # unter dem Knopf keine Stiche
stitch[top]=0; seam_h=np.minimum(seam_h,1)
# Schweißband-Steppreihe rund um den Rand (ca. 8 mm über der Kante)
d_base=(ARC*1000-8.0); sb=stitches(d_base,u*C*1000,0.55,2.6,1.0); stitch=np.maximum(stitch,sb)
# Gestickte Lüftungsösen: eine je Panel, auf ca. 76 % der Kronenhöhe
EV=float(os.environ.get('CAP_EYELET_Z','0.085')); ARCe=float(np.interp(EV,np.array(G['s'])*G['H'],np.array(G['arc'])))
eye=np.zeros_like(u); hole=np.zeros_like(u)
for k in range(6):
    uc=np.mod(0.5+1/12+k/6,1.0); dx=(np.mod(u-uc+0.5,1)-0.5)*C*1000; dy=(ARC-ARCe)*1000; rr=np.sqrt(dx*dx+dy*dy)
    ang=np.arctan2(dy,dx); ringst=0.6+0.4*np.cos(ang*28)                       # Satinstiche rund um die Öse
    eye=np.maximum(eye,np.clip(1-np.abs(rr-2.35)/0.85,0,1)**0.7*ringst); hole=np.maximum(hole,np.clip((1.45-rr)/0.3,0,1))
h=h+0.55*eye-0.6*hole
alb=alb*(1+0.28*eye[...,None])*(1-0.75*hole[...,None])
h=h-0.55*seam_h+0.35*stitch
alb=alb*(1-0.30*seam_h[...,None])*(1+0.36*stitch[...,None])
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
v2=(1-(np.arange(H2)+0.5)/H2)[:,None]*np.ones((1,W2)); u2=((np.arange(W2)+0.5)/W2)[None,:]*np.ones((H2,1))
L=np.interp(u2,np.array(G['bu']),np.array(G['bL']))         # Schirmlänge je u (m)
de=(1-v2)*L*1000                                            # mm bis Außenkante
along=u2*G['brim_edge_len']*1000
t2,n2,slub2=twill(W2,H2,G['brim_edge_len']*1000/W2)
st=np.zeros((H2,W2))
for k in range(int(os.environ.get('CAP_BRIM_ROWS','7'))):
    st=np.maximum(st,stitches(de-(4.5+k*8.0),along,0.55,2.6,1.0))
st*= (L*1000>de+6)                                          # nur auf dem Schirm, nicht am Ansatz
edge=np.exp(-(de/1.2)**2)
h2=0.5+0.18*(t2-0.5)+0.05*n2+0.35*st-0.25*edge
alb2=np.ones((H2,W2,3))*NAVY*(1+0.012*slub2[...,None]+0.02*n2[...,None])*(1+0.40*st[...,None])*(1-0.12*edge[...,None])
alb2=_s(_l(np.clip(alb2,0,1))*np.array([float(x) for x in os.environ.get('CAP_BRIM_MUL','0.80,0.80,0.80').split(',')]))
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
# Stickgarn-Rot: im Katalogfoto dunkles, warmes Rot (gemessen ca. 142/37/28), das Motiv-Rot ist heller/pinker
_R=rgb[...,0]; _red=(_R>0.55)&(rgb[...,1]<0.35)&(rgb[...,2]<0.4)
rgb=np.where(_red[...,None],rgb*np.array([float(x) for x in os.environ.get('CAP_RED_MUL','0.74,0.62,0.48').split(',')]),rgb)
yy,xx=np.mgrid[0:PH,0:PW].astype(np.float32); hh=np.zeros_like(al); lines=np.zeros_like(al); shade=np.zeros_like(al); rng=np.random.default_rng(11)
mm_p=float(os.environ.get('CAP_PATCH_MM','95'))/PW        # mm pro Patch-Pixel
angs=[35,-40,80,10,60,-15]
for k in range(K):
    m=(full==k).astype(np.uint8)
    if m.sum()==0: continue
    dist=cv2.distanceTransform(m,cv2.DIST_L2,3)*mm_p           # mm zum Flächenrand
    dome=np.clip(dist/1.6,0,1)**0.6                             # Satinstich wölbt sich (Unterlage), sichtbar im Streiflicht
    th=np.radians(angs[k%len(angs)]); r=(xx*np.cos(th)+yy*np.sin(th))*mm_p
    ln=0.5+0.5*np.cos(2*np.pi*r/0.38)                           # Fadenabstand ca. 0,38 mm
    # Fadenstruktur, die auch bei 0,6 mm/px sichtbar bleibt: unregelmäßige Streifen quer zur Stichreihe (entlang des Fadens)
    nz=rng.standard_normal((PH//4+1,PW//4+1)).astype(np.float32)
    cs,sn_=np.cos(th),np.sin(th); Mrot=cv2.getRotationMatrix2D((PW/8,PH/8),-np.degrees(th),1.0)
    nz=cv2.GaussianBlur(nz,(0,0),sigmaX=9,sigmaY=0.8); nz=cv2.warpAffine(nz,Mrot,(nz.shape[1],nz.shape[0]),borderMode=cv2.BORDER_REFLECT)
    nz=cv2.resize(nz,(PW,PH),interpolation=cv2.INTER_LINEAR); nz/=nz.std()+1e-6
    sheen=1.0+0.11*np.cos(2*th-np.radians(70))                  # Fadenglanz hängt von der Stichrichtung ab (anisotrop)
    hh+=m*(0.75*dome+0.10*ln+0.06*nz); lines+=m*ln; shade+=m*(sheen*(1+0.07*nz)-1)
edges=cv2.Canny((np.clip(rgb,0,1)*255).astype(np.uint8),40,90)>0
hh=np.where(cv2.dilate(edges.astype(np.uint8),np.ones((3,3),np.uint8))>0,hh*0.55,hh)   # Stichkanten zwischen Farben
# Merrow-Kante: dichter Fadenwulst rund um den Aufnäher, Stiche quer zur Kante (Teilung ca. 1,1 mm)
A8=(al>0.5).astype(np.uint8); dO=cv2.distanceTransform(A8,cv2.DIST_L2,5)*mm_p; RIM=float(os.environ.get('CAP_MERROW_MM','1.2'))
rim=(dO<RIM)&(A8>0); cy,cx=np.array(np.nonzero(A8)).mean(1); Rm=0.5*(PW+PH)/4*mm_p
sarc=np.arctan2((yy-cy),(xx-cx))*Rm; rope=0.5+0.5*np.cos(2*np.pi*sarc/1.1)
prof=np.sqrt(np.clip(1-((dO-RIM/2)/(RIM/2))**2,0,1))
hh=np.where(rim,0.25+0.6*prof*(0.92+0.08*rope),hh)
rgb=np.where(rim[...,None],np.array([0.86,0.86,0.87])*(0.95+0.05*rope[...,None])*(0.85+0.15*prof[...,None]),rgb)
rgbE=rgb*(0.88+0.14*lines[...,None])*(1+np.where(rim,0,shade)[...,None])
al=np.clip(cv2.GaussianBlur(al,(0,0),2.0)*1.15,0,1)                # Fadenkante statt Vektorkante
Image.fromarray((np.dstack([np.clip(rgbE,0,1),al])*255).round().astype(np.uint8),'RGBA').save(D+'patch_alb.png')
Image.fromarray(normal_map(cv2.GaussianBlur(np.clip(0.3+0.7*hh,0,1)*al,(0,0),1.2),float(os.environ.get('CAP_PATCH_NS','14')))).save(D+'patch_nrm.png')
print('Texturen: Krone',W,'x',H,'(%.2f mm/px)'%mm_u,'Schirm',W2,'x',H2,'Patch',PW,'x',PH,'Farben',K)
