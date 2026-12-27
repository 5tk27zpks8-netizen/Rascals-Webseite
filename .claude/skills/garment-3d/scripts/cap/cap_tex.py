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
    p=float(os.environ.get('CAP_KOEPER_MM','1.0'))/mm_per_px   # Köpergrat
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
h=0.5+0.34*(t-0.5)+0.04*n
alb=np.ones((H,W,3))*NAVY*(1+0.012*slub[...,None]+0.02*n[...,None]+0.12*(t[...,None]-0.5))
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
h=h+0.80*eye-0.6*hole
alb=alb*(1+0.50*eye[...,None])*(1-0.75*hole[...,None])
h=h-0.55*seam_h+0.35*stitch
_saum=np.exp(-(ARC*1000/1.3)**2); h=h-0.5*_saum                     # Saumkante rundet nach innen, dunkle Kerbe zum Schirm
alb=alb*(1-float(os.environ.get('CAP_SAUM','0.30'))*_saum[...,None]*np.where(np.abs(u-0.5)<0.21,1,0.0)[...,None])*(1-0.30*seam_h[...,None])*(1+0.36*stitch[...,None])
# weiche, ungleiche Helligkeitswolken (Stoff liegt nie voellig gleichmaessig), an der Rueckseite staerker
_wo=float(os.environ.get('CAP_WOLKEN','0'))
if _wo:
    _w=cv2.resize(np.pad(np.random.default_rng(11).standard_normal((12,24)),((0,0),(4,4)),mode='wrap').astype(np.float32),(W*32//24,H),interpolation=cv2.INTER_CUBIC)[:,W*4//24:W*4//24+W]
    _w=cv2.GaussianBlur(_w,(0,0),60); _w/=_w.std(); alb=alb*(1+_wo*np.clip(_w,-2,2)*(0.4+0.6*np.clip((np.abs(u-0.5)-0.15)/0.15,0,1)))[...,None]
def normal_map(hh,strength,mx=None,my=None):
    gx=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,0,1,ksize=3)/8
    if mx is not None: gx=gx*np.clip(0.15/mx,0.2,3); gy=gy*np.clip(0.15/my,0.2,3)      # Steigung in mm statt in Texeln
    N=np.dstack([-gx*strength,gy*strength,np.ones_like(gx)]); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    return ((N*0.5+0.5)*255).round().astype(np.uint8)
def save(name,a,hh,strength=6.0,**kw):
    Image.fromarray((np.clip(a,0,1)*255).round().astype(np.uint8)).save(D+name+'_alb.png')
    Image.fromarray(normal_map(hh,strength,**kw)).save(D+name+'_nrm.png')
save('crown',alb,h)

# ---------- Schirm: u = Winkel entlang der Ansatzkante, v = 0 Ansatz .. 1 Außenkante
_G=np.load(D+'cap_geo.npz'); _BP=_G['brim']; _FL=_G['flach']; _GR=_G['flach_mm']; W2=2048; MMB=_GR[0]/W2; H2=int(round(_GR[1]/MMB))
from scipy.interpolate import griddata
_iv,_iu=np.meshgrid(np.linspace(0,1,_BP.shape[0]),np.linspace(0,1,_BP.shape[1]),indexing='ij'); _q=np.meshgrid((np.arange(W2//2)+.5)*2*MMB,_GR[1]-(np.arange(H2//2)+.5)*2*MMB)
u2,v2=[cv2.resize(np.where(np.isnan(a),b,a).astype(np.float32),(W2,H2),interpolation=cv2.INTER_LINEAR) for a,b in [(griddata(_FL.reshape(-1,2),w.ravel(),tuple(_q),method='linear'),griddata(_FL.reshape(-1,2),w.ravel(),tuple(_q),method='nearest')) for w in (_iu,_iv)]]
L=np.interp(u2,np.array(G['bu']),np.array(G['bL']))         # Schirmlänge je u (m)
de=(1-v2)*L*1000                                            # mm bis Außenkante
def _reihe(d):                                                # Bogenlaenge entlang der Nahtlinie im Abstand d (mm) zur Aussenkante, je Texelspalte
    from scipy.ndimage import map_coordinates
    uu=np.linspace(0,1,2048); vk=np.clip(1-d/np.maximum(np.interp(uu,np.array(G['bu']),np.array(G['bL']))*1000,1e-6),0,1); q=np.stack([map_coordinates(_BP[...,c],[vk*(_BP.shape[0]-1),uu*(_BP.shape[1]-1)],order=1,mode='nearest') for c in range(3)],1)
    return np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))])*1000
t2,n2,slub2=twill(W2,H2,MMB)
st=np.zeros((H2,W2))
for k in range(int(os.environ.get('CAP_BRIM_ROWS','7'))):
    st=np.maximum(st,stitches(de-(4.5+k*8.0),np.interp(u2,np.linspace(0,1,2048),_reihe(4.5+k*8.0)),0.55,2.6,1.0))
st*= (L*1000>de+0.3)                                          # nur auf dem Schirm, nicht am Ansatz
edge=np.exp(-(de/1.2)**2)
_an=np.exp(-(np.clip(v2*L*1000-3.0,0,None)/3.2)**1.5)                 # Kontaktschatten am Ansatz
h2=0.5+0.26*(t2-0.5)+0.05*n2+0.35*st-0.25*edge
alb2=np.ones((H2,W2,3))*NAVY*(1+0.012*slub2[...,None]+0.02*n2[...,None]+0.12*(t2[...,None]-0.5))*(1-0.45*_an[...,None])*(1+float(os.environ.get('CAP_NAHT_HELL','0.40'))*st[...,None])*(1-0.03*edge[...,None])
alb2=_s(_l(np.clip(alb2,0,1))*np.array([float(x) for x in os.environ.get('CAP_BRIM_MUL','0.80,0.80,0.80').split(',')]))
save('brim',alb2,h2,6*0.15/MMB)

# ---------- Stickerei-Patch aus dem Katalogmotiv
mot=Image.open(MOTIV).convert('RGBA'); a=np.array(mot); ys,xs=np.where(a[...,3]>20); mot=mot.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
if os.environ.get('CAP_LUECKE'):                              # Freistellfehler im Motivbild (nur in der Arbeitskopie): offene Luecken im Kasten x0,y0,x1,y1 schwarz schliessen
    from scipy.ndimage import binary_fill_holes
    x0,y0,x1,y1=map(int,os.environ['CAP_LUECKE'].split(',')); a=np.array(mot); s_=(a[...,3]>120).astype(np.uint8); c_=cv2.morphologyEx(cv2.copyMakeBorder(s_,60,60,60,60,cv2.BORDER_CONSTANT),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(47,47)))[60:-60,60:-60]
    f_=binary_fill_holes(c_>0)&(a[...,3]<250); k_=np.zeros_like(f_); k_[y0:y1,x0:x1]=True; f_&=k_; q=a[...,3:4]/255.; a[...,:3]=np.where(f_[...,None],a[...,:3]*q+np.array([8,6,8])*(1-q),a[...,:3]); a[...,3][f_]=255; mot=Image.fromarray(a)
PW=int(os.environ.get('CAP_PATCH_PX','2048')); PH=int(round(PW*mot.size[1]/mot.size[0]))
M=np.array(mot.resize((PW,PH),Image.LANCZOS)).astype(np.float32)/255.
rgb,al=M[...,:3],M[...,3]
# Farbflächen trennen (k-means auf der Motivpalette), je Fläche eigene Stichrichtung
GLATT=int(os.environ.get('CAP_GLATT','0'))   # >0: Risse/Sprenkel des Motivs nur als Farbe, nicht als Relief
rgbK=cv2.medianBlur((np.clip(rgb,0,1)*255).astype(np.uint8),GLATT).astype(np.float32)/255. if GLATT else rgb
px=rgbK[al>0.5].reshape(-1,3); Z=np.float32(px); crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5)
K=int(os.environ.get('CAP_COLORS','4')); _,lab,cen=cv2.kmeans(Z,K,None,crit,3,cv2.KMEANS_PP_CENTERS)
full=np.full(al.shape,-1); full[al>0.5]=lab.ravel()
if GLATT:                                                     # duenne dunkle Risse/Konturen: Relief laeuft durch, nur die Garnfarbe wechselt
    from scipy.ndimage import distance_transform_edt
    dk=int(np.argmin(cen.sum(1))); d_=(full==dk).astype(np.uint8); gr=cv2.dilate(cv2.morphologyEx(d_,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23))),np.ones((9,9),np.uint8)); du=(d_>0)&(gr==0)
    ix=distance_transform_edt(du|(full<0),return_distances=False,return_indices=True); full=np.where(du,full[ix[0],ix[1]],full)
# Stickgarn-Rot: im Katalogfoto dunkles, warmes Rot (gemessen ca. 142/37/28), das Motiv-Rot ist heller/pinker
_R=rgb[...,0]; _red=(_R>0.55)&(rgb[...,1]<0.35)&(rgb[...,2]<0.4)
rgb=np.where(_red[...,None],rgb*np.array([float(x) for x in os.environ.get('CAP_RED_MUL','0.74,0.62,0.48').split(',')]),rgb)
yy,xx=np.mgrid[0:PH,0:PW].astype(np.float32); hh=np.zeros_like(al); lines=np.zeros_like(al); shade=np.zeros_like(al); rng=np.random.default_rng(11)
mm_p=float(os.environ.get('CAP_PATCH_MM','95'))/PW        # mm pro Patch-Pixel
angs=[35,-40,80,10,60,-15]
TEILE=[(full==k,angs[k%len(angs)]) for k in range(K)]
if GLATT:                                                     # jede Farbflaeche (Buchstabe) mit eigener Stichrichtung
    TEILE=[]
    for k in range(K):
        nn_,lb=cv2.connectedComponents((full==k).astype(np.uint8)); gz=np.bincount(lb.ravel()); klein=np.isin(lb,np.nonzero(gz<2500)[0])&(lb>0)
        if klein.any(): TEILE.append((klein,angs[k%len(angs)]))
        for q,i_ in enumerate([i for i in range(1,nn_) if gz[i]>=2500]): TEILE.append((lb==i_,([32,24,38,28,42,26,34][q%7] if cen[k].min()>0.45 else [22,-28,48,-8,64,-50,8][q%7]) if k!=dk else 0))
FAD=float(os.environ.get('CAP_FADEN_MM','0.38'))
for m,wink in TEILE:
    m=m.astype(np.uint8)
    if m.sum()==0: continue
    dist=cv2.distanceTransform(m,cv2.DIST_L2,3)*mm_p           # mm zum Flächenrand
    dome=np.clip(dist/1.6,0,1)**0.6                             # Satinstich wölbt sich (Unterlage), sichtbar im Streiflicht
    th=np.radians(wink); r=(xx*np.cos(th)+yy*np.sin(th))*mm_p
    ln=0.5+0.5*np.cos(2*np.pi*r/FAD)                           # Fadenabstand ca. 0,38 mm
    # Fadenstruktur, die auch bei 0,6 mm/px sichtbar bleibt: unregelmäßige Streifen quer zur Stichreihe (entlang des Fadens)
    nz=rng.standard_normal((PH//4+1,PW//4+1)).astype(np.float32)
    cs,sn_=np.cos(th),np.sin(th); Mrot=cv2.getRotationMatrix2D((PW/8,PH/8),-np.degrees(th),1.0)
    nz=cv2.GaussianBlur(nz,(0,0),sigmaX=9,sigmaY=0.8); nz=cv2.warpAffine(nz,Mrot,(nz.shape[1],nz.shape[0]),borderMode=cv2.BORDER_REFLECT)
    nz=cv2.resize(nz,(PW,PH),interpolation=cv2.INTER_LINEAR); nz/=nz.std()+1e-6
    sheen=1.0+(0.17 if GLATT else 0.11)*np.cos(2*th-np.radians(70))                  # Fadenglanz hängt von der Stichrichtung ab (anisotrop)
    hh+=m*(0.75*dome+(0.24*ln*(np.where(full==dk,0.4,1)) +0.012*nz if GLATT else 0.10*ln+0.06*nz)); lines+=m*ln; shade+=m*(sheen*(1+0.07*nz)-1)
edges=cv2.Canny(((full+1)*50).astype(np.uint8),20,40)>0 if GLATT else cv2.Canny((np.clip(rgbK,0,1)*255).astype(np.uint8),40,90)>0
hh=np.where(cv2.dilate(edges.astype(np.uint8),np.ones((3,3),np.uint8))>0,hh*0.55,hh)   # Stichkanten zwischen Farben
# Merrow-Kante: dichter Fadenwulst rund um den Aufnäher, Stiche quer zur Kante (Teilung ca. 1,1 mm)
A8=(al>0.5).astype(np.uint8); dO=cv2.distanceTransform(cv2.copyMakeBorder(A8,4,4,4,4,cv2.BORDER_CONSTANT),cv2.DIST_L2,5)[4:-4,4:-4]*mm_p; RIM=float(os.environ.get('CAP_MERROW_MM','1.2'))
rim=(dO<RIM)&(A8>0)&(RIM>0); cy,cx=np.array(np.nonzero(A8)).mean(1); Rm=0.5*(PW+PH)/4*mm_p
sarc=np.arctan2((yy-cy),(xx-cx))*Rm; rope=0.5+0.5*np.cos(2*np.pi*sarc/1.1)
prof=np.sqrt(np.clip(1-((dO-RIM/2)/max(RIM/2,1e-6))**2,0,1))
hh=np.where(rim,0.25+0.6*prof*(0.92+0.08*rope),hh)
rgb=np.where(rim[...,None],np.array([0.86,0.86,0.87])*(0.95+0.05*rope[...,None])*(0.85+0.15*prof[...,None]),rgb)
rgbE=rgb*(0.88+0.14*lines[...,None])*(1+np.where(rim,0,shade*(np.where(rgb.min(-1)>0.5,0.5,1) if GLATT else 1))[...,None])
al=np.clip(cv2.GaussianBlur(al,(0,0),2.0)*1.15,0,1)                # Fadenkante statt Vektorkante
Image.fromarray((np.dstack([np.clip(rgbE,0,1),al])*255).round().astype(np.uint8),'RGBA').save(D+'patch_alb.png')
Image.fromarray(normal_map(cv2.GaussianBlur(np.clip(0.3+0.7*hh,0,1)*al,(0,0),1.2),float(os.environ.get('CAP_PATCH_NS','14')))).save(D+'patch_nrm.png')
print('Texturen: Krone',W,'x',H,'(%.2f mm/px)'%mm_u,'Schirm',W2,'x',H2,'Patch',PW,'x',PH,'Farben',K)
