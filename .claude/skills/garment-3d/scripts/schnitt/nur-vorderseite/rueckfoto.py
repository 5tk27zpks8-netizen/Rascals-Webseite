# Druck aus dem Vorderfoto nehmen und daraus die (im Katalog fehlende) Rückseite bauen: gespiegelt, eigenes Stoffbild, Hals geschlossen
import numpy as np, cv2
from PIL import Image
import gewebe as G
I=np.array(Image.open('front.png').convert('RGB')).astype(np.float32); al=np.array(Image.open('front_rgba.png').split()[-1]); a=al>127; H,W=a.shape
lg=np.log(np.maximum(I,2)); pm=cv2.dilate((np.load('printmask_front.npy')>0.04).astype(np.uint8),cv2.getStructuringElement(2,(9,9)))>0
KAEST=[(570,820,310,770),(170,240,300,770),(570,890,300,560)]; pr=[G.hoch(lg,11)[y0:y1,x0:x1] for y0,y1,x0,x1 in KAEST]
def tief(L,w,qs=(70,34,16,8)):
    w=w.astype(np.float32); R=None
    for q in qs:
        s=cv2.GaussianBlur(w,(0,0),q); g=cv2.GaussianBlur(L*w[...,None],(0,0),q)/np.maximum(s,1e-4)[...,None]; c=np.clip((s-0.03)/0.3,0,1)[...,None]; R=g if R is None else R*(1-c)+g*c
    return R
Q=G.quilt(pr,H,W,seed=3); Q2=G.quilt(pr,H,W,seed=8); np.save('quilt.npy',Q); ok=a&~pm
m=cv2.GaussianBlur(pm.astype(np.float32),(0,0),1.2)[...,None]; leer=lg*(1-m)+(tief(lg,ok)+Q)*m
Image.fromarray(np.clip(np.exp(leer),0,255).astype(np.uint8)).save('front_leer.png')
# Rückseite: Kragen und Halsöffnung füllen, dann spiegeln (c = Mittelachse*2)
c=1072; yy,xx=np.mgrid[0:H,0:W]; hals=(((xx-536)/150.)**2+((yy-70)/122.)**2<1); w=a&~hals; w&=cv2.erode(a.astype(np.uint8),np.ones((9,9)))>0; T=tief(leer,w,(60,30,14)); hf=G.hoch(leer,11)
glatt=cv2.GaussianBlur(hals.astype(np.float32),(0,0),5)[...,None]; b=leer*(1-glatt)+(T+Q2)*glatt
# eigener Faltenwurf hinten: Hell-Dunkel-Band des echten Rückenfotos von Folie 16, über das gleiche Schnittgitter übertragen
f16=np.load('../tee/form.npz'); f12=np.load('form.npz'); q16=np.array(Image.open('../tee/back_leer.png').convert('L')).astype(np.float32); l16=np.log(np.maximum(q16,3)); band=cv2.GaussianBlur(l16,(0,0),4)-cv2.GaussianBlur(l16,(0,0),40)
from scipy.interpolate import griddata
_d=(tief(leer,ok|(a&pm),(6,6))-tief(leer,ok|(a&pm),(40,40)))[600:900,300:770].reshape(-1,3); _g=_d.mean(1); KC=(_d*_g[:,None]).sum(0)/(_g*_g).sum(); print('Farbgang der Falten',KC.round(2))
oben_=np.clip((620-np.arange(1024))/160,0,1)[:,None]; band=band*(1-oben_)+(cv2.GaussianBlur(l16,(0,0),15)-cv2.GaussianBlur(l16,(0,0),50))*oben_   # Bereich des Folie-16-Drucks: nur weiche Falten
P12=f12['rumpf_h_Ph']; P16=f16['rumpf_h_Ph']; k=np.s_[::4,::4]; z=np.stack([griddata(P12[k].reshape(-1,2),P16[k].reshape(-1,2)[:,i],(xx,yy),method='linear') for i in (0,1)],-1).astype(np.float32); inn=np.isfinite(z[...,0]); z=np.where(np.isfinite(z),z,0)
fal=cv2.remap(band,z[...,0],z[...,1],cv2.INTER_LINEAR); d=cv2.distanceTransform(np.pad(inn[:, :].astype(np.uint8),((0,400),(0,0)),mode='edge'),2,5)[:H]; ge=np.clip((d-8)/45,0,1); ge=ge*ge*(3-2*ge)*np.clip((yy-95)/50,0,1); ge=ge[:,::-1]*0+cv2.warpAffine(ge.astype(np.float32),np.float32([[-1,0,c],[0,1,0]]),(W,H)); fal=cv2.warpAffine(fal,np.float32([[-1,0,c],[0,1,0]]),(W,H)); 
def falte(P,b0,am):   # weiche Falte entlang einer Kurve: Lichtkante, daneben Schattenseite
    P=np.array(P,float); from scipy.interpolate import PchipInterpolator as PC; t=np.linspace(0,1,len(P)); s=np.linspace(0,1,260); Q=PC(t,P)(s); from scipy.spatial import cKDTree; dd,i=cKDTree(Q).query(np.c_[xx.ravel(),yy.ravel()]); T_=np.gradient(Q,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); v=np.c_[xx.ravel(),yy.ravel()]-Q[i]; sd=(v[:,0]*T_[i,1]-v[:,1]*T_[i,0]); e=np.sin(np.pi*np.clip(s[i],0,1))**0.8*np.exp(-(np.maximum(dd-np.abs(sd),0)/14)**2); return (am*e*(np.exp(-0.5*(sd/b0)**2)-0.75*np.exp(-0.5*((sd-1.9*b0)/(1.25*b0))**2))).reshape(H,W)
FZ=[([(232,240),(206,310),(178,392)],7,.60),([(842,236),(872,312),(896,388)],7,.60),([(262,300),(248,380),(236,440)],6,.45),([(812,296),(828,372),(842,436)],6,.45),([(300,330),(400,405),(505,440),(585,432)],13,.62),([(776,338),(690,430),(600,486),(520,500)],14,.55),([(306,372),(352,470),(398,560),(430,650)],8,.75),([(318,455),(340,560),(352,660),(330,760)],9,.60),([(766,365),(716,470),(668,570),(640,690)],8,.75),([(752,450),(734,560),(716,665),(742,770)],9,.60),([(352,250),(404,300),(452,382)],10,.62),([(716,246),(668,306),(618,392)],10,.64),([(470,600),(486,690),(478,790)],10,.42),([(602,560),(590,660),(604,760)],10,.45),([(420,742),(520,772),(650,756)],9,.30)]
fal=fal*0.5+sum(falte(*q) for q in FZ); ge=(ge*(1-np.clip((yy-735)/75,0,1)))[...,None]
b=b*(1-ge)+ge*(tief(leer,ok|(a&pm),(60,45))+0.9*np.clip(fal,-.6,.60)[...,None]*KC+Q2)
in_=(a|hals)&(yy>60); L_=tief(b,in_,(40,20)); g_=L_.mean(-1,keepdims=True); mc=np.median(tief(lg,ok,(40,20))[a&(yy>560)&(yy<900)],0); b=b+(mc+(g_-mc.mean())*KC-L_)*ge   # gleicher Farbton wie vorn
# Saum- und Ärmelfalten hinten nicht als Spiegelbild: am Saum seitenverkehrt und verschoben, an den Ärmeln quer verzogen (Rand und Nähte bleiben liegen)
xl_=np.array([np.where(r)[0][0] if r.any() else 0 for r in a],np.float32)[:,None]; xr_=np.array([np.where(r)[0][-1] if r.any() else W-1 for r in a],np.float32)[:,None]
X_,Y_=xx.astype(np.float32),yy.astype(np.float32); s_=np.clip((X_-xl_)/np.maximum(xr_-xl_,1),0,1); be=np.maximum(np.sin(np.pi*s_),0)**0.8*np.clip((870-Y_)/60,0,1)
fx=xl_+(1-s_)*(xr_-xl_)+62*be*np.sin(2*np.pi*(s_*0.8+0.1)); fy=Y_+be*(16*np.sin(2*np.pi*s_*1.35+0.6)-6); bh=cv2.remap(b.astype(np.float32),fx.astype(np.float32),fy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
wh=np.clip((Y_-690)/70,0,1); wh=(wh*wh*(3-2*wh))[...,None]
_dr=cv2.distanceTransform(a.astype(np.uint8),2,5); _dr=np.clip((_dr-6)/38,0,1); _dr=_dr*_dr*(3-2*_dr)
fx=X_.copy()
for sd in (0,1):
    e_=xl_ if sd==0 else xr_; i_=232. if sd==0 else 842.; q_=np.nan_to_num((X_-e_)/np.where(np.abs(i_-e_)<1,1,i_-e_),nan=-1.); m_=(q_>0)&(q_<1)&(Y_>200)&(Y_<590); fx+=np.where(m_,np.maximum(np.sin(np.pi*np.clip(q_,0,1)),0)**1.2*np.minimum(1,np.abs(i_-e_)*0.30/34)*np.clip((Y_-200)/90,0,1)*(24 if sd==0 else 27)*_dr*np.sin(Y_/70.+(0.4 if sd==0 else 2.1)),0)
fx=np.where(X_<=xl_+12,X_,np.where(X_>=xr_-12,X_,np.clip(fx,xl_+12,xr_-12)))
b=cv2.remap(b.astype(np.float32),fx.astype(np.float32),Y_,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); b=b*(1-wh)+bh*wh
# in den verzogenen Bereichen nur Licht und Schatten übernehmen, die Waschung kommt unverzerrt aus dem Stoffbild
iw=a&~hals; lo_=tief(b,iw,(24,7)); ws_=np.where((X_<240)|(X_>832),np.clip((_dr-0.45)/0.35,0,1)*np.clip((Y_-215)/60,0,1),0); wr_=np.maximum(ws_,wh[...,0]*np.clip((be-0.04)/0.2,0,1)*np.clip((848-Y_)/18,0,1))
wr_=cv2.GaussianBlur(wr_.astype(np.float32),(0,0),6)[...,None]; b=b*(1-wr_)+(lo_+Q2+sum(falte(*q) for q in (([(238,236),(214,306),(188,388)],5,.62),([(836,232),(864,306),(888,384)],5,.62),([(268,318),(256,390),(246,448)],5,.40),([(806,314),(820,382),(832,444)],5,.40)))[...,None])*wr_
aus=~a&~hals; b=np.where(aus[...,None],T,b)
M=np.float32([[-1,0,c],[0,1,0]]); f=lambda A: cv2.warpAffine(A,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); bb=np.clip(np.exp(f(b)),0,255); ba=f(np.where(hals&(yy>60)&(yy<200),255,al).astype(np.uint8))
Image.fromarray(bb.astype(np.uint8)).save('back.png'); Image.fromarray(np.dstack([bb.astype(np.uint8),ba])).save('back_rgba.png')
z=lambda n: np.array(Image.open(n).convert('RGB')); o=np.hstack([z('front_leer.png'),z('back.png')]); Image.fromarray((255*(o/255.)**.6).astype(np.uint8)).save('b2.png')
