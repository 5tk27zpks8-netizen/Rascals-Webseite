# Folie 20: getragenes Polo (Model im Foto) auf das Schnittgerüst von Folie 19 legen (Rahmen 1122x1402), Haut, Gürtel, Hintergrund, Kragen, rote Leiste und Logo aus dem Stoffbild nehmen
import cv2,numpy as np,json
from scipy.ndimage import distance_transform_edt as edt
_src=open('masse.py').read(); F,B={},{}; mir=lambda P,c: np.c_[c-np.atleast_2d(np.array(P,float))[:,0],np.atleast_2d(np.array(P,float))[:,1]]; exec(_src)
s,tx,ty=.635,177.9,57.0; json.dump(dict(s=s,tx=tx,ty=ty),open('lage.json','w')); W,H=1088,1024; h0,w0=1402,1122
q0=cv2.imread('katalog-original.png').astype(np.float32); k0=1.157; M=np.float32([[k0,0,560-596*k0],[0,k0,214-504*k0]]); p=cv2.warpAffine(q0,M,(w0,h0),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255)
zf=lambda P: (np.array(P,float)-[tx,ty])/s
U=np.vstack([zf(F['hem']),zf(F['sideR']),zf(F['inR']),zf(F['cufR'])[::-1],zf(F['outR'])[::-1],zf(F['shR'])[::-1],zf(F['neck'])[::-1],zf(F['shL'])[::-1],zf(F['outL']),zf(F['cufL']),zf(F['inL'])[::-1],zf(F['sideL'])[::-1]])
poly=lambda P,v=1: cv2.fillPoly(np.zeros((h0,w0),np.uint8),[np.round(np.array(P)*16).astype(np.int32)],v,shift=4)
ss_=cv2.resize(cv2.fillPoly(np.zeros((h0*4,w0*4),np.uint8),[np.round(U*4*16).astype(np.int32)],255,shift=4),(w0,h0),interpolation=cv2.INTER_AREA)/255.; a=(ss_>.5).astype(np.uint8); np.save('maske.npy',a); q=ss_.astype(np.float32)
KRAG=[(365,117),(362,160),(360,200),(364,214),(400,216),(440,218),(470,214),(490,212),(509,214),(530,237),(543,252),(556,270),(566,286),(573,276),(587,257),(602,238),(618,216),(634,204),(655,214),(690,216),(730,212),(758,210),(760,170),(756,117),(700,0),(420,0)]
mk=cv2.dilate(poly(KRAG),np.ones((3,3))); kn=np.zeros((h0,w0),np.uint8); cv2.circle(kn,(561,334),13,1,-1); cv2.circle(kn,(497,229),13,1,-1)
rotm=poly([(452,192),(463.5,199),(478,220),(494,245),(506,277),(517,312),(523,345),(528,378),(532,420),(535,420),(537,369),(546,320),(556,300),(567,286),(543,252),(512,205),(505,190)])
LX0,LY0,LX1,LY1=700.9,309.8,819.2,422.8; ml=np.zeros((h0,w0),np.uint8); ml[300:434,692:828]=1
cu=np.zeros((h0,w0),np.uint8)
for x in list(range(30,250))+list(range(872,1090)):
    z=np.where(a[:650,x])[0]
    if len(z) and z.max()>540: cu[z.max()-44:z.max()+3,x]=1
# Stoff erkennen: dunkles Marine, keine Haut, kein Gürtel, kein Hintergrund
g3=cv2.GaussianBlur(p,(0,0),1.2); blau=(g3[...,0]>g3[...,2]+2)&(g3.max(2)<115)&(g3[...,2]<70); blau|=(g3.max(2)<42)&(poly([(255,560),(865,560),(865,960),(255,960)])>0); guert=poly([(230,1140),(262,1128),(310,1075),(365,1042),(420,1024),(470,1016),(560,1014),(700,1012),(765,1018),(820,1045),(860,1090),(890,1140),(930,1145),(930,1402),(200,1402),(200,1140)])
tief=cv2.dilate(guert,np.ones((17,17))); stoff=blau&(tief==0)&(cv2.dilate(mk,np.ones((13,13)))==0)&(cv2.dilate(rotm,np.ones((7,7)))==0)&(kn==0)&(cu==0)&(ml==0); stoff=cv2.erode(cv2.morphologyEx(stoff.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5))),np.ones((11,11)))>0
l=np.log(np.maximum(p,2)); w_=stoff.astype(np.float32)
def fuell(L,w):   # Lücken aus der Umgebung füllen, erst fein, dann weit
    R=None
    for sg in (90,40,18,8):
        c=cv2.GaussianBlur(w,(0,0),sg); v=cv2.GaussianBlur(L*w[...,None],(0,0),sg)/np.maximum(c,1e-5)[...,None]; k=np.clip((c-.05)/.3,0,1)[...,None]; R=v if R is None else R*(1-k)+v*k
    return R
FU=fuell(l,w_); wx=cv2.GaussianBlur(w_,(0,0),2.0); wx=np.clip((wx-.5)*2,0,1)[...,None]; L=l*wx+FU*(1-wx)
# unten: Der Bund war über den Gürtel gerafft. Falten dort abschwächen, darunter weich weiterführen
yy=np.arange(h0); tr=np.median(L[stoff],0); YA=790.; src=np.where(yy>YA,YA+112*(1-np.exp(-(yy-YA)/112.)),yy).astype(np.float32)   # ab YA: Falten gestreckt weiterführen (Stoff hängt frei), oberhalb der Raffung über dem Gürtel
br=cv2.GaussianBlur(L,(0,0),70); mi=cv2.GaussianBlur(L,(0,0),4); mx=np.repeat(np.arange(w0,dtype=np.float32)[None],h0,0); my=np.repeat(src[:,None],w0,1); fo=cv2.remap((mi-br).astype(np.float32),mx,my,cv2.INTER_LINEAR); fo=fo.reshape(h0,w0,3)
gew=np.interp(yy,[790,1000,1195],[1,.60,.18])[:,None,None]; fo=fo*gew
pa=(L-mi)[500:740,430:670]; pa=pa-pa.mean((0,1)); wi=np.hanning(240)[:,None]*np.hanning(240)[None]; rg_=np.random.default_rng(3); no_=rg_.normal(0,1,(h0,w0)).astype(np.float32); ko=np.dstack([cv2.filter2D(no_,-1,(pa[...,k]*wi).astype(np.float32)) for k in range(3)]); ko*=pa.std()/ko.std()   # Korn mit demselben Spektrum wie auf der Brust, ohne Wiederholung
ft=np.interp(yy,[790,850],[1,0])[:,None,None]; L=tr+(br-tr)*np.interp(yy,[700,900],[1,.35])[:,None,None]+fo+(L-mi)*ft+ko*np.sqrt(1-ft**2)
f=np.exp(L).astype(np.float32); cv2.imwrite('stoff.png',np.vstack([(255*(np.hstack([f*q[...,None],p])/255)**.55)]).clip(0,255).astype(np.uint8))
def lege(b,ks=1):
    if s*ks<1: b=cv2.GaussianBlur(b,(0,0),.45/(s*ks))
    return cv2.warpAffine(b,np.float32([[s*ks,0,(tx+.5*s)*ks-.5],[0,s*ks,(ty+.5*s)*ks-.5]]),(W*ks,H*ks),flags=cv2.INTER_CUBIC if s*ks>=1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
u=cv2.bilateralFilter(f,9,10,3.0); glatt=u+(f-u)*.9
R=lege(glatt).clip(0,255); A=lege(q).clip(0,1)
cv2.imwrite('front.png',(R*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8)); np.save('front2.npy',lege(glatt,2).mean(2).astype(np.float32))
cv2.imwrite('katalog-vorn.png',lege(p).clip(0,255).astype(np.uint8)); cv2.imwrite('kragen_foto.png',lege(p,3).clip(0,255)[0:800,1050:2150].astype(np.uint8))
P=np.clip(mk+kn+ml+cu,0,1).astype(np.float32); np.save('printmask_front.npy',lege(P).clip(0,1)); np.save('printmask_back.npy',np.zeros((H,W),np.float32))
np.save('hals.npy',lege(np.clip(mk+cv2.dilate(poly([(440,200),(680,200),(640,280),(610,300),(610,455),(520,455),(500,320),(470,240)]),np.ones((9,9))),0,1).astype(np.float32)).clip(0,1))
# rote Unterleiste: Schattierung aus dem Foto (Rotkanal), Lücken gefüllt
r_=p[...,2]; wr=((r_>110)&(p[...,1]<70)&(cv2.erode(rotm,np.ones((3,3)))>0)).astype(np.float32); wr[kn>0]=0; rL=fuell(np.repeat(np.log(np.maximum(r_,2))[...,None],3,2),wr)[...,0]; wk=np.clip((cv2.GaussianBlur(wr,(0,0),1.2)-.5)*2,0,1); rL=np.log(np.maximum(r_,2))*wk+rL*(1-wk); rL=cv2.GaussianBlur(rL.astype(np.float32),(0,0),2.2); med=np.median(np.log(r_[wr>0])); np.save('rot.npy',(rL-med).astype(np.float32)); print('Rot RGB',np.median(p[wr>0],0)[::-1].round(1))
# Logo: Bausteine des Vereinsmotivs, angeordnet wie im Foto (Maße im 7,6-fach vergrößerten Ausschnitt)
mo=cv2.imread('/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/hellenstein-rascals-weiss.png',-1)[...,3].astype(np.float32); te=cv2.imread('/home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/text-rascals-weiss.png',-1)[...,3].astype(np.float32)
SK=1.8; X0,Y0,X1,Y1=1095,90,1872,832; CW,CH=int((X1-X0)*SK),int((Y1-Y0)*SK); D=np.zeros((CH+24,CW+24),np.float32); G=np.full((CH+24,CW+24),248.,np.float32); z_=1/.7825
def setz(I,q_,b,val=None):   # Ausschnitt q_ (x0,y0,x1,y1) an die Stelle b setzen
    global D,G
    c=I[int(q_[1]):int(np.ceil(q_[3])),int(q_[0]):int(np.ceil(q_[2]))]; ww,hh=int(round((b[2]-b[0])*SK)),int(round((b[3]-b[1])*SK)); c=cv2.resize(c,(ww,hh),interpolation=cv2.INTER_AREA if ww<c.shape[1] else cv2.INTER_CUBIC).clip(0,255); x,y=int(round((b[0]-X0)*SK))+12,int(round((b[1]-Y0)*SK))+12
    D[y:y+hh,x:x+ww]=np.maximum(D[y:y+hh,x:x+ww],c)
def kasten(I,x0,y0,x1,y1): c=I[y0:y1,x0:x1]>127; ys=np.where(c.any(1))[0]; xs=np.where(c.any(0))[0]; return (x0+xs[0],y0+ys[0],x0+xs[-1]+1,y0+ys[-1]+1)
n,lb,st,_=cv2.connectedComponentsWithStats((mo>127).astype(np.uint8)); cen=st[:,1]+st[:,3]/2; ob=np.zeros_like(mo); he=np.zeros_like(mo); ta=np.zeros_like(mo)
gr=[k for k in range(1,n) if st[k,4]>60]; heid=max(gr,key=lambda k: st[k,2] if st[k,3]>300 else 0); hx=st[heid]
for k in gr:
    x,y,w2,h2,_a=st[k]; m=lb==k
    if y+h2/2>890*z_: ta[m]=mo[m]
    elif k!=heid and y<255: ob[m]=mo[m]
    elif y<720*z_ and y+h2<=715*z_: he[m]=mo[m]
kb=lambda I: kasten(I,0,0,I.shape[1],I.shape[0]); setz(ob,kb(ob),(1095,90,1872,322)); dT=cv2.distanceTransform((ta>127).astype(np.uint8),2,5); sw=2*np.percentile(dT[dT>0],90); kd=5; print('Strich',sw,kd); ta=cv2.dilate(ta,cv2.getStructuringElement(2,(kd,kd))); setz(ta,kb(ta),(1165,777,1862,832))
# Helm: äußerer weißer Rand schmaler als in der Vorlage, dünne Linie entlang der weißen Schale
hb=kb(he); h1=cv2.copyMakeBorder((he[hb[1]:hb[3],hb[0]:hb[2]]>127).astype(np.uint8),30,30,30,30,cv2.BORDER_CONSTANT,value=0); _,lz=cv2.connectedComponents((h1==0).astype(np.uint8)); voll=(lz!=lz[0,0]); dV=cv2.distanceTransform(voll.astype(np.uint8),2,5); _,l1,s1,_=cv2.connectedComponentsWithStats(h1); 
aus=11; h2_=h1.copy(); h2_[dV<aus]=0; 
h2_=h2_[30-0:-30,30:-30].astype(np.float32)*255; h2_=cv2.GaussianBlur(h2_,(0,0),1.2); hk=kasten(h2_,0,0,h2_.shape[1],h2_.shape[0]); setz(h2_,hk,(1212,268,1768,598))
T=[]; n,lt,s2,_=cv2.connectedComponentsWithStats((te>127).astype(np.uint8)); T=sorted([tuple(q_[:4]) for q_ in s2[1:] if q_[4]>300]); print('Buchstaben',len(T))
if len(T)!=7:
    d=(te>127).sum(0).astype(np.float32); w2=te.shape[1]; cut=[0]
    for k in range(1,7): e=int(w2*k/7); r0=max(e-int(w2*.05),0); cut.append(r0+int(np.argmin(cv2.GaussianBlur(d[None],(0,0),1.2)[0][r0:e+int(w2*.05)])))
    cut.append(w2); T=[(a_,0,b_-a_,te.shape[0]) for a_,b_ in zip(cut[:-1],cut[1:])]
for t_,b in zip(T,[(1166,602,1286,752),(1290,632,1386,752),(1394,632,1474,753),(1481,632,1564,753),(1570,632,1668,752),(1674,632,1762,752),(1774,602,1866,753)]): setz(te,kasten(te,t_[0],t_[1],t_[0]+t_[2],t_[1]+t_[3]),b)
_yy,_xx=np.mgrid[0:D.shape[0],0:D.shape[1]]; kx,ky=(1520-X0)*SK+12,(400-Y0)*SK+12; kae=np.clip((_xx-kx)/30,0,1)*np.clip((_yy-ky)/30,0,1)*np.clip(((600-Y0)*SK+12-_yy)/8,0,1); G=248-34*kae   # Gitter im Foto etwas grauer
o=np.dstack([G*.99,G*.985,G,D]); m_=12/CW*(LX1-LX0); m2=12/CH*(LY1-LY0); cv2.imwrite('decal_front.png',o.clip(0,255).astype(np.uint8))
T_=lambda x,t: x*s+t; json.dump({'front':dict(x0=T_(LX0-m_,tx),x1=T_(LX1+m_,tx),y0=T_(LY0-m2,ty),y1=T_(LY1+m2,ty))},open('decal.json','w'))
v=o[...,:3]*(D[...,None]/255)+np.array([60,30,24])*(1-D[...,None]/255); c_=cv2.resize(p[304:428,695:825],(v.shape[1],int(v.shape[1]*124/130)),interpolation=3); hhh=max(v.shape[0],c_.shape[0]); cv2.imwrite('w.png',np.hstack([cv2.copyMakeBorder(x_.clip(0,255).astype(np.uint8),0,hhh-x_.shape[0],0,20,cv2.BORDER_CONSTANT) for x_ in (v,c_)]))
gg=cv2.GaussianBlur(p,(0,0),2)[stoff]; Lh=gg.mean(1); print('Farbgang')
for lo,hi in ((6,12),(12,18),(18,23),(23,28),(28,32),(32,36),(36,40),(40,44),(44,50),(50,60),(60,80)):
    k=(Lh>=lo)&(Lh<hi); print(lo,k.sum(),gg[k].mean(0)[::-1].round(1) if k.sum() else '')
for nm,b in dict(brust=(300,330,480,420),mitte=(400,600,720,720),aermel=(80,350,150,450),blattL=(380,150,440,185),blattR=(670,60,700,150),knopf=(556,329,567,340),bund=(70,585,180,610)).items(): print(nm,p[b[1]:b[3],b[0]:b[2]].reshape(-1,3).mean(0)[::-1].round(1))
