# Druck: Spieler-Motiv der Folie 61 (dort nachgezogen), auf dieses Rückenfoto verzogen: Passpunkte -> Dünnplatten-Spline -> Feinabgleich über den Bildfluss.
# Auf dem Hoodie fehlen einige Schweife und die Farben sind gedeckter. Vorn kein Druck (der Katalog zeigt nur den Rücken)
import cv2,json,numpy as np
from scipy.interpolate import RBFInterpolator as RBF
from scipy.ndimage import map_coordinates as mc
D=cv2.imread('../sh61/decal_back.png',-1).astype(np.float32); hd,wd=D.shape[:2]; f=wd/1500.
# Passpunkte: (x,y in der Vorlage, 1500 breit) -> (x,y im Foto, 16 je echtem Pixel ab Pixel 34,34)
T='''62 180 65 235;38 690 55 705;340 120 320 150;345 440 322 505;410 95 405 100;500 75 490 95;360 455 345 480;550 365 540 410;580 100 560 110;710 50 700 80;580 360 565 410;715 300 705 340
730 200 720 220;878 55 860 90;875 330 855 380;800 365 790 410;925 65 905 100;1010 70 990 100;885 385 870 410;1075 425 1050 455;1085 95 1065 140;1165 110 1150 165;1085 440 1080 480;1240 425 1200 415;1220 505 1215 535
1240 190 1220 220;1425 185 1385 230;1262 480 1250 490;1390 620 1350 650;1440 500 1390 520;695 360 650 415;552 480 512 520;832 470 785 520;700 680 690 745;770 480 715 545;720 365 685 420
390 490 370 530;435 630 410 670;145 750 155 800;330 815 320 860;575 690 545 750;335 690 335 730;470 640 470 690;880 770 850 870;585 930 575 985;740 915 725 945;950 570 910 640;890 750 865 790;1020 640 970 680
1100 690 1060 740;1165 850 1115 930;1260 850 1190 920;1180 1030 1125 1085;1320 1080 1225 1135;1355 970 1265 1050;880 840 870 900;900 990 880 1060;965 940 950 1000;740 970 715 1060;610 1050 590 1070;720 1160 690 1215;870 1250 830 1290
920 1020 905 1085;1050 1080 1020 1180;870 1120 855 1195;1000 1165 990 1230;960 1175 930 1250;1030 1220 1010 1310;1265 1270 1215 1400;1230 1365 1185 1440;1130 1130 1085 1190;1160 1455 1110 1540;1205 1380 1165 1480;1010 1310 985 1390
170 1040 280 1050;565 880 560 940;320 1140 415 1150;1190 520 1140 575;1080 460 1060 545;1260 630 1200 650'''.replace('\n',';')
T=np.array([[float(v) for v in q.split()] for q in T.split(';')]); a,b=T[:,:2],T[:,2:]
k=1179/157.; from lage import SK,CX,OY
auf=lambda p: np.stack([544+((p[...,0]/16+34)*k-CX)*SK,40+((p[...,1]/16+34)*k-OY)*SK],-1)   # Fotoausschnitt -> Arbeitsfläche
# ---- Schweife, die es auf dem Hoodie nicht gibt
W=np.zeros((hd,wd),np.uint8); z=lambda P: cv2.fillPoly(W,[np.round(np.array(P,float)*f).astype(np.int32)],255)
z([(150,955),(300,870),(395,822),(440,838),(400,868),(290,915),(200,950)]); z([(480,1140),(520,1090),(600,1062),(618,1088),(640,1130),(600,1160)]); z([(585,1130),(640,1130),(700,1185),(790,1210),(870,1262),(930,1300),(1000,1325),(1060,1400),(1110,1470),(1060,1500),(780,1400),(590,1230)])
z([(985,985),(1130,1040),(1130,1075),(1065,1062),(1000,1030)]); z([(1120,1100),(1180,1110),(1340,1220),(1340,1260),(1275,1235),(1215,1190),(1165,1150)]); z([(1185,650),(1330,740),(1310,800),(1225,790),(1190,745)])
al=D[...,3]*(1-cv2.GaussianBlur(W.astype(np.float32)/255,(0,0),2)); P=np.dstack([D[...,:3]*al[...,None]/255,al/255])
I=cv2.imread('roh_back.png').astype(np.float32); X0,Y0,X1,Y1=270,232,825,832; q=4; Z=cv2.resize(I[Y0:Y1,X0:X1],None,fx=q,fy=q,interpolation=cv2.INTER_CUBIC); ho,br=Z.shape[:2]
zi=auf(b); zur=RBF(zi,a*f-0,kernel='thin_plate_spline',smoothing=8.); gx,gy=np.arange(X0,X1+8,8.),np.arange(Y0,Y1+8,8.); G=np.stack(np.meshgrid(gx,gy),-1); M=zur(G.reshape(-1,2)).reshape(G.shape)
yy,xx=np.mgrid[0:ho,0:br].astype(np.float32); mx,my=[mc(M[...,c],[yy/q/8,xx/q/8],order=1,mode='nearest').astype(np.float32) for c in (0,1)]
Ps=cv2.GaussianBlur(P,(0,0),1.2)
rem=lambda mx,my,S=Ps: cv2.remap(S,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
hell=lambda A: (np.clip(A.max(-1)/200.,0,1)**.7*255)
def wie(B,g=(.72,.72,.72),s=9.5): B=cv2.GaussianBlur(B,(0,0),s); return B[...,:3]*np.array(g,np.float32)+15*(1-B[...,3:])
for it in range(5):   # Feinabgleich
    O=wie(rem(mx,my)); fl=cv2.DISOpticalFlow_create(2); fl.setFinestScale(2); A_,B_=[cv2.cvtColor(np.clip(v*1.2,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY) for v in (Z,O)]; v=fl.calc(A_,B_,None); v=np.clip(cv2.GaussianBlur(v,(0,0),60),-22,22)*.9*(lambda e: np.clip(e/90.,0,1))(np.minimum(np.minimum(xx-14*q,br-28*q-xx),np.minimum(yy-14*q,ho-yy))[...,None].clip(0)); print('Fluss px',np.abs(v).mean().round(2)/q)
    mx,my=cv2.remap(mx,xx+v[...,0],yy+v[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),cv2.remap(my,xx+v[...,0],yy+v[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
# Der Fluss verzerrt örtlich (ausgefranste Kontur am R): gesamte Abbildung durch ein weiches Polynom ersetzen, gewichtet mit dem Motiv
_a=rem(mx,my)[...,3]; _g=16; _u,_v=(xx/br*2-1),(yy/ho*2-1); _t=lambda u,v: np.stack([u**i*v**j for i in range(9) for j in range(9-i)],-1); _w=(cv2.GaussianBlur(_a,(0,0),12)[::_g,::_g]*np.clip(xx[::_g,::_g]/120,0.02,1)*(1+2.5*np.clip((yy[::_g,::_g]/ho-.72)/.15,0,1))+1e-3).ravel(); _au=cv2.dilate((_a>.15).astype(np.uint8),np.ones((61,61))); _B=_t(_u[::_g,::_g],_v[::_g,::_g]).reshape(len(_w),-1)
for _n in (0,1):
    _z=(mx,my)[_n]; _c=np.linalg.lstsq(_B*_w[:,None],_z[::_g,::_g].ravel()*_w,rcond=None)[0]; _p=sum(_c[k]*q for k,q in enumerate(_u**i*_v**j for i in range(9) for j in range(9-i))).astype(np.float32); print('Glättung px','Schuhe',(_p-_z)[(_a>.5)&(yy>ho*.85)].mean().round(1),'R',(_p-_z)[(_a>.5)&(xx<br*.12)&(yy<ho*.45)].mean().round(1),np.abs((_p-_z)[_a>.5]).mean().round(2),np.quantile(np.abs((_p-_z)[_a>.5]),.95).round(2)); mx,my=(_p,my) if _n==0 else (mx,_p)
# ---- Farben: vier Farbfamilien der Vorlage, Zielton aus dem Foto (Kernpixel)
N=1.15; big=lambda A: cv2.resize(A,(int(br*N),int(ho*N)),interpolation=cv2.INTER_CUBIC); mx2,my2=big(mx),big(my); U=cv2.remap(D[...,:3],mx2,my2,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255); AL=cv2.remap(al,mx2,my2,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT).clip(0,255)/255
bgr=lambda *c: np.array(c[::-1],np.float32); proto=dict(rot=bgr(235,30,35),blau=bgr(20,70,150),haut=bgr(200,120,60),weiss=bgr(235,228,212))
def fam(U): c=U/(U.max(-1,keepdims=True)+12); w=np.stack([np.exp(-((c-p/(p.max()+12))**2).sum(-1)/.035) for p in proto.values()],-1); return w/(w.sum(-1,keepdims=True)+1e-3)
w=fam(U); lo=cv2.resize(cv2.GaussianBlur((w*(AL>.6)[...,None]*(U.max(-1)>70)[...,None]).astype(np.float32),(0,0),8.),(br,ho),interpolation=cv2.INTER_AREA); Ul=cv2.resize(cv2.GaussianBlur((U*AL[...,None]),(0,0),8.),(br,ho),interpolation=cv2.INTER_AREA); ga=[]; uz=[]; zz=[]
for i,(n,p) in enumerate(proto.items()):
    m=lo[...,i]>np.quantile(lo[...,i],.985); zt,ut=np.median(Z[m],0),np.median(Ul[m],0); g=zt/np.maximum(ut,4); ga.append(g); uz.append(ut); zz.append(zt); print(n,'Foto RGB',zt[::-1].round(),'Vorlage',ut[::-1].round(),'Faktor',ga[-1][::-1].round(2),'n',m.sum())
# eine lineare Farbumrechnung (3x3) statt Faktoren je Farbe: keine Säume an den Konturen
Uz=np.array(uz); Zz=np.array(zz); q_=np.array([1,1,.7,1.3])[:,None]; MF=np.linalg.lstsq(np.vstack([Uz*q_,np.eye(3)*25]),np.vstack([Zz*q_,np.eye(3)*25*.7]),rcond=None)[0].astype(np.float32); print('Umrechnung RGB',(Uz@MF)[:,::-1].round().tolist()); C=np.maximum(U@MF,0); C=C.clip(0,255)
# Schriftzug: blauer Schein im Foto dunkler, helle Kontur schmaler und matter als in der Vorlage
yv=mc(my2,[np.arange(C.shape[0])[:,None]*np.ones(C.shape[1])[None],np.ones(C.shape[0])[:,None]*np.arange(C.shape[1])[None]],order=0)/f; xv=mx2/f; bog=np.interp(xv,[0,150,330,560,750,1000,1250,1420,1500],[765,600,505,395,350,395,500,640,650]); obn=np.clip((bog-yv)/18+.5,0,1)[...,None]
wb=np.clip((U[...,:1]-U[...,2:])/60,0,1); hl=np.clip((U.min(-1,keepdims=True)-70)/90,0,1); hl=np.maximum(hl,0); C=C*(1-.42*wb*obn*(1-hl)); C=C*(1-obn*hl*.16); print('Schriftzug angepasst')
_bu=((hl[...,0]>.5)|((U[...,2]>120)&(U[...,0]<110)))&(AL>.5); _bu=cv2.morphologyEx(_bu.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5))); _d=cv2.distanceTransform(1-_bu,2,5); AL=AL*(1-obn[...,0]*np.clip((_d-17)/11,0,1)*(1-0)); AL=(AL*cv2.GaussianBlur(cv2.resize(_au.astype(np.float32),AL.shape[::-1],interpolation=cv2.INTER_LINEAR),(0,0),6)).astype(np.float32)   # nichts außerhalb des Motivs; blauer Rand außen schmaler
# weiße Kontur links am R: Lücken der Vorlage entlang der Linie schließen
_cc=C.astype(np.float32).copy(); _pr=(C*AL[...,None]); _kl=cv2.morphologyEx(_pr.astype(np.float32),cv2.MORPH_CLOSE,np.ones((75,3),np.uint8)); _kl=cv2.GaussianBlur(_kl,(0,0),1.2); _hw=np.clip((_kl.min(2)-70)/40,0,1); _xx,_yy=np.meshgrid(np.arange(C.shape[1]),np.arange(C.shape[0])); _bx=np.clip((_xx-140)/10,0,1)*np.clip((228-_xx)/10,0,1)*np.clip((_yy-470)/15,0,1)*np.clip((1035-_yy)/15,0,1); _hw=(_hw*_bx)[...,None].astype(np.float32); C=C*(1-_hw)+_kl*_hw; AL=np.maximum(AL,_hw[...,0])
O=wie(cv2.resize(np.dstack([C*AL[...,None],AL]).astype(np.float32),(br,ho),interpolation=cv2.INTER_AREA),(1,1,1),9.); print('Deckung %.3f'%np.corrcoef(O.ravel(),Z.ravel())[0,1])
u=lambda a_: cv2.resize(a_.clip(0,255).astype(np.uint8),(int(br*.5),int(ho*.5)),interpolation=cv2.INTER_AREA); cv2.imwrite('dk_back.png',np.hstack([u(Z),u(O),u(np.abs(O-Z)),u(cv2.resize(C*AL[...,None]+15*(1-AL[...,None]),(br,ho),interpolation=cv2.INTER_AREA))]))
cv2.imwrite('decal_back.png',np.dstack([C,AL*255]).clip(0,255).astype(np.uint8)); import os; os.path.exists('decal_back0.png') and os.remove('decal_back0.png')
json.dump(dict(back=dict(x0=float(X0),x1=float(X1),y0=float(Y0),y1=float(Y0+(Y1-Y0)*.970))),open('decal.json','w'))
pm=np.zeros((1024,1088),np.float32); pm[Y0:Y1,X0:X1]=cv2.resize(cv2.GaussianBlur(AL.astype(np.float32),(0,0),8),(X1-X0,Y1-Y0),interpolation=cv2.INTER_AREA); pm=np.maximum(pm,cv2.GaussianBlur(((I.max(2)-I.min(2)>22)&(np.arange(1024)[:,None]>248)&(np.arange(1024)[:,None]<815)&(np.abs(np.arange(1088)-548)<275)).astype(np.float32),(0,0),2)); _l=I.mean(2); _x=(_l>cv2.GaussianBlur(np.minimum(_l,24),(0,0),14)+5)&(np.arange(1024)[:,None]>248)&(np.arange(1024)[:,None]<830)&(np.abs(np.arange(1088)-548)<262)&((np.arange(1024)[:,None]<690)|(np.arange(1088)>400)); _x=cv2.dilate(cv2.morphologyEx(_x.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2))),np.ones((7,7))); pm=np.maximum(cv2.dilate(pm,np.ones((7,7))),cv2.GaussianBlur(_x.astype(np.float32),(0,0),1.5)); np.save('printmask_back.npy',pm)   # alles, was heller als der Stoff ist, zählt zum Druck: sonst bleiben Schatten des Fotodrucks im Stoff
