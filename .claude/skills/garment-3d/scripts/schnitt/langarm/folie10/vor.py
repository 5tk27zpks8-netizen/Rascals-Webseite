# Folie 10: Bilder auf der Arbeitsfläche freistellen (Umriss aus masse.py), Druckmasken, Katalogbilder für den Vergleich, Motive
import cv2,numpy as np,json
from scipy.interpolate import PchipInterpolator as PC
F,B={},{}; exec(open('masse.py').read())
def C(P,n=900): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; return PC(L[k],P[k],axis=0)(np.linspace(0,L[-1],n))
W,H=1088,1024; Z=4
def fl(*Ps): m=np.zeros((H*Z,W*Z),np.uint8); [cv2.fillPoly(m,[np.round(((np.array(P)+.5)*Z-.5)*16).astype(np.int32)],255,cv2.LINE_AA,4) for P in Ps]; return m
def bild(n,Q,oben,cu):
    r=np.vstack([C(Q['hem']),C(Q['sideR']),C(Q['armR']),C(Q['shR'])[::-1],oben,C(Q['shL'])[::-1],C(Q['armL'])[::-1],C(Q['sideL'])[::-1]])
    ar=[np.vstack([C(Q['arm'+s]),C(Q['out'+s]),C(Q[cu+s]),C(Q['in'+s])[::-1]]) for s in 'LR']; a=cv2.resize(fl(r,*ar),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    R=cv2.imread('roh_%s.png'%n).astype(np.float32); fest=cv2.erode((a>.99).astype(np.uint8),np.ones((3,3)))>0; ix=cv2.distanceTransformWithLabels((~fest).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; y,x=np.where(fest); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[y,x]]=R[y,x]; G=np.where(fest[...,None],R,lut[ix])   # Randpixel ohne Hintergrundanteil
    cv2.imwrite(n+'.png',(G*a[...,None]+255*(1-a[...,None])).astype(np.uint8)); cv2.imwrite(n+'_rgba.png',np.dstack([G,a*255]).astype(np.uint8)); return G,a
rim=np.array([(430,36),(436,27),(445,21),(457,17.5),(475,15.5),(510,14.5),(543,14.5),(577,14.5),(610,15.5),(627,18),(638,21.5),(645,25)],float)
bild('front',F,np.vstack([C(F['kaR']),rim[::-1],C(F['kaL'])[::-1]]),'cufh'); cv2.imwrite('fv.png',cv2.imread('front.png'))
kr=np.array([(670,107),(660,96),(653,86),(652,70),(651,55),(649.5,38)],float); kl=np.array([(440.5,38),(437,52),(435.5,68),(434,86),(429,95),(417.5,107)],float)
bild('back',B,np.vstack([C(kr),C(B['topb'])[::-1],C(kl)]),'cuf'); cv2.imwrite('fh.png',cv2.imread('back.png'))
S,tx,ty=np.load('lage_front.npy'); S,txb,tyb=np.load('lage_back.npy')
# --- Helmlogo: Vereinsvorlage, weißer Rand so schmal wie im Foto
i=cv2.imread('/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/helm-logo-farbig.png',-1); i=cv2.copyMakeBorder(i,20,20,20,20,cv2.BORDER_CONSTANT,value=(0,0,0,0)); al=i[...,3]>127; c=i[...,:3].astype(int); weiss=al&(c.min(2)>200)
n,l,st,_=cv2.connectedComponentsWithStats(((~al)|weiss).astype(np.uint8),connectivity=4); koerper=l!=l[2,2]; rot=al&(c[...,2]>120)&(c[...,1]<70); nav=koerper&~weiss&~rot; U=4
gr=lambda m: np.clip((cv2.GaussianBlur(cv2.resize(m.astype(np.float32),None,fx=U,fy=U,interpolation=cv2.INTER_CUBIC),(0,0),4.2)-.5)*2.2+.5,0,1)
K_=gr(koerper); RA=17; aus=np.clip(RA*U+.5-cv2.distanceTransform((K_<.5).astype(np.uint8),2,5),0,1); aus=cv2.GaussianBlur(aus.astype(np.float32),(0,0),3); N_,R_=gr(nav)[...,None],gr(rot)[...,None]; WE,NA_,RO=[np.float32(q) for q in ((246,243,242),(46,26,18),(20,8,214))]; O=WE*(1-np.clip(N_+R_,0,1))+(NA_*N_+RO*R_)/np.maximum(N_+R_,1)
yy,xx=np.where(aus>.5); x0,x1,y0,y1=xx.min(),xx.max()+1,yy.min(),yy.max()+1; O,aus=O[y0:y1,x0:x1],aus[y0:y1,x0:x1]
LX0,LY0,LX1,LY1=611.5,267.5,748,343.5; print('Logo Seitenverhältnis',O.shape[1]/O.shape[0],'Foto',(LX1-LX0)/(LY1-LY0))
O=cv2.copyMakeBorder(O,24,24,24,24,cv2.BORDER_REPLICATE); aus=cv2.copyMakeBorder(aus,24,24,24,24,cv2.BORDER_CONSTANT,value=0); m=24/(O.shape[1]-48)*(LX1-LX0); D=cv2.resize(np.dstack([O,aus*255]),(1500,int(1500*O.shape[0]/O.shape[1])),interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8); cv2.imwrite('decal_front.png',D)
J={'front':dict(x0=LX0-m,x1=LX1+m,y0=LY0-m,y1=LY1+m)}
# --- RASCALS hinten: dieselbe Buchstabenform wie auf Folie 18, nur die sieben Buchstaben
P9=[ # Buchstaben (außen, innen) in 1/9 Pixel des gedrehten Ausschnitts
([(50,248),(240,248),(286,295),(286,452),(244,494),(272,592),(300,592),(300,663),(215,663),(172,500),(144,500),(144,592),(163,592),(163,663),(50,663),(50,592),(71,592),(71,320),(50,320)],[(144,322),(215,322),(215,425),(144,425)]),
([(420,248),(513,248),(580,592),(598,592),(598,663),(493,663),(493,592),(506,592),(501,562),(430,562),(425,592),(441,592),(441,663),(332,663),(332,592),(358,592)],[(466,375),(489,491),(443,491)]),
([(680,248),(800,248),(847,295),(847,371),(774,371),(774,320),(706,320),(706,418),(800,418),(847,462),(847,616),(800,663),(680,663),(635,616),(635,543),(706,543),(706,592),(774,592),(774,492),(680,492),(635,450),(635,295)],None),
([(935,248),(1055,248),(1102,295),(1102,373),(1031,373),(1031,320),(962,320),(962,592),(1031,592),(1031,545),(1102,545),(1102,616),(1055,663),(935,663),(889,616),(889,295)],None),
([(1219,248),(1312,248),(1378,588),(1395,588),(1395,658),(1291,658),(1291,588),(1304,588),(1301,557),(1228,557),(1224,588),(1240,588),(1240,658),(1135,658),(1135,588),(1158,588)],[(1265,370),(1289,487),(1241,487)]),
([(1429,248),(1533,248),(1533,320),(1519,320),(1519,588),(1572,588),(1572,552),(1629,552),(1629,658),(1429,658),(1429,588),(1447,588),(1447,320),(1429,320)],None),
([(1710,248),(1830,248),(1873,295),(1873,369),(1800,369),(1800,320),(1736,320),(1736,416),(1830,416),(1873,460),(1873,612),(1830,658),(1710,658),(1665,612),(1665,541),(1736,541),(1736,588),(1800,588),(1800,490),(1710,490),(1665,447),(1665,295)],None)]
# Lage jedes Buchstabens im Foto (links oben, rechts oben, links unten, rechts unten) auf der Arbeitsfläche
VI=[((461.6,152.4),(482,150),(462.4,187),(483.6,184.4)),((487,149.4),(511,149.4),(487,183.8),(511,183.8)),((512.6,149),(533,149),(512.6,184),(533,184)),((536,149),(556,149),(536,184),(556,184)),((558,149.4),(582.4,149.4),(558,183.8),(582.4,183.8)),((585,149.6),(606.4,149.8),(585,183.8),(606.4,184)),((609,150),(627.4,151.6),(608.8,184.6),(628.6,186.6))]
BX0,BY0,BX1,BY1=456,144,634,192; Z_=16; A_=np.zeros((int((BY1-BY0)*Z_),int((BX1-BX0)*Z_)),np.uint8)
for (a_,i_),V in zip(P9,VI):
    a_=np.array(a_,float); lo,hi=a_.min(0),a_.max(0); V=np.array(V)
    for q_,f_ in ((a_,255),(i_,0)):
        if q_ is None: continue
        t=(np.array(q_,float)-lo)/(hi-lo); U_,W_=t[:,:1],t[:,1:]; P=(V[0]*(1-U_)+V[1]*U_)*(1-W_)+(V[2]*(1-U_)+V[3]*U_)*W_; cv2.fillPoly(A_,[np.round(((P-[BX0,BY0])*Z_-.5)*16).astype(np.int32)],f_,cv2.LINE_AA,4)
A_=cv2.GaussianBlur(A_.astype(np.float32),(0,0),4); A_=((A_/255-.5)*3+.5+.12).clip(0,1)*255   # Ecken wie im Druck leicht gerundet
rn=np.random.default_rng(3); no=cv2.GaussianBlur(rn.normal(0,1,A_.shape).astype(np.float32),(0,0),3); no/=no.std(); w=np.repeat((243+2.5*no)[...,None],3,2); w[...,2]-=2
cv2.imwrite('decal_back.png',np.dstack([w,A_]).clip(0,255).astype(np.uint8)); J['back']=dict(x0=BX0,x1=BX1,y0=BY0,y1=BY1)
json.dump(J,open('decal.json','w'))
# --- Druckmasken: Motiv und Reißverschluss mit Leiste werden im Stofffoto geglättet
P=np.zeros((H,W),np.float32); cv2.rectangle(P,(604,260),(755,351),1,-1); cv2.fillPoly(P,[np.int32([(505,150),(590,150),(566,205),(566,381),(520,381),(520,205)])],1); np.save('printmask_front.npy',P); P=np.zeros((H,W),np.float32); cv2.rectangle(P,(453,141),(637,195),1,-1); np.save('printmask_back.npy',P)
# Kontrolle
def aufn(d,x0,y0,x1,y1,n,k=6):
    b=J[n]; R=cv2.imread('roh_%s.png'%n)[y0:y1,x0:x1]; R=cv2.resize(R,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC).astype(np.float32); g=np.median(R[:20].reshape(-1,3),0); d=cv2.imread(d,-1).astype(np.float32); T=np.float32([[(b['x1']-b['x0'])*k/d.shape[1],0,(b['x0']-x0)*k],[0,(b['y1']-b['y0'])*k/d.shape[0],(b['y0']-y0)*k]]); d=cv2.warpAffine(cv2.GaussianBlur(d,(0,0),1.5),T,(R.shape[1],R.shape[0])); al=d[...,3:]/255; return np.hstack([R,d[...,:3]*al+g*(1-al)])
u=aufn('decal_front.png',600,255,760,355,'front'); v=aufn('decal_back.png',450,138,640,198,'back',5); o=np.zeros((u.shape[0]+v.shape[0],max(u.shape[1],v.shape[1]),3)); o[:u.shape[0],:u.shape[1]]=u; o[u.shape[0]:,:v.shape[1]]=v; cv2.imwrite('dk.png',o.clip(0,255).astype(np.uint8))
