# Druck von Folie 8: RASCALS als Vektorbuchstaben, am senkrechten Rückendruck gemessen und per Ausgleich ans Foto gelegt; vorn dieselben Buchstaben klein. HELLENSTEIN aus Manrope, zwei rote Linien
import cv2,numpy as np,json
from PIL import Image,ImageDraw,ImageFont
from scipy.optimize import least_squares as _ls
def least_squares(f,t0,diff_step=.05,x_scale=1,max_nfev=40):   # um 10 verschoben, damit die relative Schrittweite auch bei Null greift
    o=_ls(lambda q:f(q-10),np.asarray(t0,float)+10,diff_step=diff_step/10,max_nfev=max_nfev); o.x=o.x-10; return o
I=cv2.imread('../kfol/8_9.png').astype(np.float32); BX0,BY0,BX1,BY1=418,60,498,275; b=cv2.rotate(I[BY0:BY1,BX0:BX1],cv2.ROTATE_90_COUNTERCLOCKWISE); h,w=b.shape[:2]
P9=[ # Buchstaben (außen, innen) in 1/9 Pixel des gedrehten Ausschnitts
([(50,248),(240,248),(286,295),(286,452),(244,494),(272,592),(300,592),(300,663),(215,663),(172,500),(144,500),(144,592),(163,592),(163,663),(50,663),(50,592),(71,592),(71,320),(50,320)],[(144,322),(215,322),(215,425),(144,425)]),
([(420,248),(513,248),(580,592),(598,592),(598,663),(493,663),(493,592),(506,592),(501,562),(430,562),(425,592),(441,592),(441,663),(332,663),(332,592),(358,592)],[(466,375),(489,491),(443,491)]),
([(680,248),(800,248),(847,295),(847,371),(774,371),(774,320),(706,320),(706,418),(800,418),(847,462),(847,616),(800,663),(680,663),(635,616),(635,543),(706,543),(706,592),(774,592),(774,492),(680,492),(635,450),(635,295)],None),
([(935,248),(1055,248),(1102,295),(1102,373),(1031,373),(1031,320),(962,320),(962,592),(1031,592),(1031,545),(1102,545),(1102,616),(1055,663),(935,663),(889,616),(889,295)],None),
([(1219,248),(1312,248),(1378,588),(1395,588),(1395,658),(1291,658),(1291,588),(1304,588),(1301,557),(1228,557),(1224,588),(1240,588),(1240,658),(1135,658),(1135,588),(1158,588)],[(1265,370),(1289,487),(1241,487)]),
([(1429,248),(1533,248),(1533,320),(1519,320),(1519,588),(1572,588),(1572,552),(1629,552),(1629,658),(1429,658),(1429,588),(1447,588),(1447,320),(1429,320)],None),
([(1710,248),(1830,248),(1873,295),(1873,369),(1800,369),(1800,320),(1736,320),(1736,416),(1830,416),(1873,460),(1873,612),(1830,658),(1710,658),(1665,612),(1665,541),(1736,541),(1736,588),(1800,588),(1800,490),(1710,490),(1665,447),(1665,295)],None)]
g=b.mean(2); bg=np.median(g[24:26]); ws=np.percentile(g,97.5); al=(g-bg)/(ws-bg); print('Grund',bg,'Weiß',ws,np.median(b[g>ws-4],0))
def rast(Ls,z,H,W,q=0.):   # Polygone mit z-facher Auflösung, Flächenmittel; q = Unschärfe in Bildpunkten
    m=np.zeros((H*z,W*z),np.uint8)
    for a_,i_ in Ls:
        cv2.fillPoly(m,[np.round((a_*z-.5)*256).astype(np.int32)],255,cv2.LINE_AA,8)
        if i_ is not None: cv2.fillPoly(m,[np.round((i_*z-.5)*256).astype(np.int32)],0,cv2.LINE_AA,8)
    m=m.astype(np.float32)/255; return cv2.GaussianBlur(m,(0,0),q*z) if q else m
B_=[]
for a_,i_ in P9:
    a_=np.array(a_,float)/9; n=len(a_); al_=np.vstack([a_,np.array(i_,float)/9]) if i_ else a_; ux,ix=np.unique(al_[:,0].round(2),return_inverse=True); uy,iy=np.unique(al_[:,1].round(2),return_inverse=True); x0,x1=int(al_[:,0].min())-3,int(al_[:,0].max())+4; Z=al[24:78,x0:x1]
    bau=lambda t: (lambda V:(V[:n],V[n:] if i_ else None))(np.c_[ux[ix]+t[ix],uy[iy]+t[len(ux)+iy]])
    def fe(t):
        L=[tuple(None if q is None else q-[x0,24] for q in bau(t))]; r=cv2.resize(rast(L,8,Z.shape[0],Z.shape[1],t[-1]),(Z.shape[1],Z.shape[0]),interpolation=cv2.INTER_AREA); return np.r_[(r-Z).ravel(),t[:-1]*.05]
    t0=np.r_[np.zeros(len(ux)+len(uy)),.5]; o=least_squares(fe,t0,diff_step=.08,max_nfev=40); print('Fehler %.4f -> %.4f'%((fe(t0)**2).mean(),(fe(o.x)**2).mean()),'Versatz max %.2f'%np.abs(o.x[:-1]).max(),'Unschärfe %.2f'%o.x[-1]); B_.append(bau(o.x))
# --- HELLENSTEIN: Glyphen aus Manrope, je Buchstabe Lage und Größe am Foto
fo=ImageFont.truetype('/home/user/Rascals-Webseite/teamshop-3d/assets-src/fonts/Manrope[wght].ttf',200); fo.set_variation_by_axes([800]); WORT='HELLENSTEIN'
def glyph(ch): bb=fo.getbbox(ch); im=Image.new('L',(bb[2]-bb[0],bb[3]-bb[1])); ImageDraw.Draw(im).text((-bb[0],-bb[1]),ch,255,font=fo); return np.array(im).astype(np.float32)/255
GL={c:glyph(c) for c in set(WORT)}; cap=GL['H'].shape[0]
def setz(G,x,y,s,sx,z,H,W): M=np.float32([[s*sx*z,0,x*z],[0,s*z,y*z]]); f=max(1/(s*z),1); q=cv2.GaussianBlur(np.pad(G,40),(0,0),.42*f) if f>1.2 else np.pad(G,40); M=M@np.float32([[1,0,-40],[0,1,-40],[0,0,1]]); M[:,2]+=(M[:,0]+M[:,1])*.5-.5; return cv2.warpAffine(q,M,(W*z,H*z),flags=cv2.INTER_LINEAR)
Xs=[25.2,37,48.3,58.6,68.8,79.3,91,101.7,112.2,123.2,131]; hZ=al[2:18]*1.0; WD=[]
for ch,xs in zip(WORT,Xs):
    G=GL[ch]; x0=int(xs)-3; Z=hZ[:,x0:x0+13]; s0=6.1/cap
    def fe(t): r=cv2.resize(setz(G,xs-x0+t[0],5.0+t[1]*.5-(G.shape[0]-cap)/2*s0,s0*(1+t[2]*.1),1+t[3]*.1,8,16,13),(13,16),interpolation=cv2.INTER_AREA); return np.r_[(cv2.GaussianBlur(r,(0,0),.5)-Z).ravel(),t*.12]
    o=min((least_squares(fe,[d,0,0,0],diff_step=.05,max_nfev=30) for d in (-.6,0,.6)),key=lambda o_:o_.cost); WD.append((ch,xs+o.x[0],5+o.x[1]*.5,s0*(1+o.x[2]*.1),1+o.x[3]*.1)); 
print(' '.join('%s %.1f %.1f %.2f %.2f;'%(c,x,y+2,s*cap,q) for c,x,y,s,q in WD))
xs=np.array([q[1]+GL[q[0]].shape[1]*q[3]*q[4]/2 for q in WD]); s_=np.median([q[3] for q in WD]); y_=np.median([q[2] for q in WD])+2; ws_=np.array([GL[c].shape[1] for c in WORT])*s_   # gleiche Größe und Grundlinie für alle
lu=np.diff(xs)-.5*(ws_[1:]+ws_[:-1]); lu=lu.mean(); cx=np.r_[0,np.cumsum(.5*(ws_[1:]+ws_[:-1])+lu)]; cx+=xs.mean()-cx.mean(); print('Abweichung gleichmäßiger Satz',np.abs(cx-xs).max().round(2),'Versalhöhe',s_*cap)
# --- rote Linien: Breite und Farbe aus der Summe über das Profil
def linie(y0,y1,x0,x1): p=b[y0:y1,x0:x1].mean(1); r=p-.5*(p[0]+p[-1]); s=r[:,2].sum(); yc=(np.maximum(r[:,2],0)*(np.arange(y0,y1)+.5)).sum()/np.maximum(r[:,2],0).sum(); return yc,s,r.sum(0),.5*(p[0]+p[-1])
l1,l2=linie(6,15,148,203),linie(14,24,20,200); print('Linien',l1,l2); LB=0.80; rot=np.clip(l2[3]+l2[2]/LB,0,255); rot=np.array([44,28,128.]); print('Rot BGR',rot)
def enden(y,x0,x1,t): z=cv2.GaussianBlur(b[int(y)-1:int(y)+2,:,2].mean(0)[None],(1,1),0)[0]-l2[3][2]; xa=next(x for x in range(max(x0-8,0),x1) if z[x]>t); xe=next(x for x in range(min(x1+8,w-1),x0,-1) if z[x]>t); return xa+.0,xe+1.
t_=cv2.GaussianBlur(b[...,2],(1,1),0); hl=.5*(np.median(b[9:12,150:200,2].max(0))-l1[3][2])*.75; E1,E2,E3=enden(l1[0],8,12,hl),enden(l1[0],150,200,hl),enden(l2[0],10,200,hl); E2=(E2[0],207.7); E3=(E3[0],207.7); print(E1,E2,E3)
# --- Rückendruck, 14-fach, zurückgedreht
k=14; T=rast(B_,k,h,w); H_=np.zeros_like(T)
for i,c in enumerate(WORT): G=GL[c]; H_=np.maximum(H_,setz(G,cx[i]-ws_[i]/2,y_-(G.shape[0]-cap)/2*s_,s_,1,k,h,w))
R=np.zeros_like(T)
for (xa,xe),yc in ((E1,l1[0]),(E2,l1[0]),(E3,l2[0])): R=np.maximum(R,rast([(np.array([(xa,yc-LB/2),(xe,yc-LB/2),(xe,yc+LB/2),(xa,yc+LB/2)]),None)],k,h,w))
weiss=np.median(b[g>ws-4],0)+13; rn=np.random.default_rng(3); no=lambda sh,q: (lambda z:z/z.std())(cv2.GaussianBlur(rn.normal(0,1,sh).astype(np.float32),(0,0),q))
def fertig(W_,R_,weiss=weiss): A=np.maximum(W_,R_); C=np.where((R_>W_)[...,None],rot,weiss).astype(np.float32); n=.5*no(A.shape,1.8)+.5*no(A.shape,6); return np.dstack([(C*(1+.012*n[...,None])).clip(0,255),A*255]).astype(np.uint8)
D=cv2.rotate(fertig(np.maximum(T,H_),R),cv2.ROTATE_90_CLOCKWISE); cv2.imwrite('decal_back.png',D)
# --- Brustdruck: Buchstaben einzeln an das Foto gelegt, Wort darunter als Ganzes
FX0,FY0,FX1,FY1=126,90,200,118; f=I[FY0:FY1,FX0:FX1]; gf=f.mean(2); hf,wf=gf.shape; bf=np.median(gf[:3]); wf_=np.percentile(gf,98.5); af=(gf-bf)/(wf_-bf); FB=[]
R6=[(131.9,140.3),(141.7,150.3),(151.3,158.6),(159.8,167.4),(168.4,177.3),(178.4,185.6),(186.6,194.2)]
for (a_,i_),(xa,xe) in zip(B_,R6):
    lo,hi=a_.min(0),a_.max(0); x0=int(xa-FX0)-2; x1=int(xe-FX0)+3; Z=af[1:20,x0:x1]
    def bau(t): f_=lambda q: None if q is None else np.c_[xa-FX0+t[0]+(q[:,0]-lo[0])/(hi[0]-lo[0])*(xe-xa+t[1]),94.1-FY0+t[2]+(q[:,1]-lo[1])/(hi[1]-lo[1])*(13.1+t[3])]; return f_(a_),f_(i_)
    fe=lambda t: np.r_[(cv2.resize(rast([tuple(None if q is None else q-[x0,1] for q in bau(t))],8,Z.shape[0],Z.shape[1],.42),(Z.shape[1],Z.shape[0]),interpolation=cv2.INTER_AREA)-Z).ravel(),t*.05]
    o=least_squares(fe,np.zeros(4),diff_step=.08,max_nfev=30); FB.append((bau(o.x),o.x)); print('vorn',o.x.round(2),'%.4f'%(o.cost*2/Z.size))
oy=np.median([q[0][0][:,1].min() for q in FB]); uy_=np.median([q[0][0][:,1].max() for q in FB]); FB=[tuple(None if q is None else np.c_[q[:,0],oy+(q[:,1]-p[0][:,1].min())/np.ptp(p[0][:,1])*(uy_-oy)] for q in p) for p,_ in FB]
cxr=(cx-cx[0]); tot=cxr[-1]+.5*(ws_[0]+ws_[-1]); xa,xe=142.4-FX0,183.4-FX0; Z=af[18:27]
def wort(t,z,H,W,dy=0):
    q=(xe-xa+t[1])/tot; o=np.zeros((H*z,W*z),np.float32)
    for i,c in enumerate(WORT): G=GL[c]; s=s_*q*(1+.1*t[3]); o=np.maximum(o,setz(G,xa+t[0]+(cxr[i]+.5*ws_[0])*q-.5*ws_[i]*q*(1+.1*t[3]),110.6-FY0+t[2]-dy-(G.shape[0]-cap)/2*s,s,1,z,H,W))
    return o
fe=lambda t: np.r_[(cv2.GaussianBlur(cv2.resize(wort(t,8,9,wf,18),(wf,9),interpolation=cv2.INTER_AREA),(0,0),.55)*(.6+t[4])-Z).ravel(),t*.05]; o=least_squares(fe,np.zeros(5),diff_step=.08,max_nfev=40); print('Wort vorn',o.x.round(2),'Deckung %.2f'%(.6+o.x[4]))
k2=28; Tf=rast(FB,k2,hf,wf); Hf=wort(o.x,k2,hf,wf); cv2.imwrite('decal_front.png',fertig(np.maximum(Tf,Hf),np.zeros_like(Tf),weiss-14))
# --- Lage auf der Arbeitsfläche (Kantenmaß des Ausschnitts)
J={}
for n,(x0,y0,x1,y1) in (('front',(FX0,FY0,FX1,FY1)),('back',(BX0,BY0,BX1,BY1))): S,tx,ty=np.load('lage_%s.npy'%n); J[n]=dict(x0=float(S*(x0-.5)+tx),x1=float(S*(x1-.5)+tx),y0=float(S*(y0-.5)+ty),y1=float(S*(y1-.5)+ty))
json.dump(J,open('decal.json','w')); print(J)
for n in J:
    q=J[n]; A=cv2.imread('decal_%s.png'%n,-1)[...,3].astype(np.float32)/255; MM=np.float32([[(q['x1']-q['x0'])/A.shape[1],0,q['x0']],[0,(q['y1']-q['y0'])/A.shape[0],q['y0']]]); pm=cv2.warpAffine(cv2.GaussianBlur(A,(0,0),6),MM,(1088,1024)); np.save('printmask_%s.npy'%n,cv2.dilate((pm>.08).astype(np.uint8),cv2.getStructuringElement(2,(7,7))).astype(np.float32))
aufn=lambda D_,ph,s: (lambda A,o_: np.hstack([cv2.resize(ph,(o_.shape[1],o_.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,255),o_]))(0,cv2.resize(D_[...,:3]*(D_[...,3:]/255.)+np.array([48,30,24.])*(1-D_[...,3:]/255.),None,fx=s,fy=s,interpolation=cv2.INTER_AREA))
v=aufn(D,I[BY0:BY1,BX0:BX1],.6); u=aufn(cv2.imread('decal_front.png',-1),f,.5); H0=max(v.shape[0],u.shape[0]); o=np.zeros((H0,v.shape[1]+u.shape[1]+20,3)); o[:v.shape[0],:v.shape[1]]=v; o[:u.shape[0],v.shape[1]+20:]=u; cv2.imwrite('dk.png',o)
