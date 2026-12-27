# Freistellen aus den gemessenen Kanten; das eingewebte Markenetikett im Ausschnitt wird mit Stofffarbe gefüllt (nur für die Textur, fv.png bleibt das Katalogfoto)
import cv2,numpy as np
from scipy.interpolate import PchipInterpolator as PC
A=None; F,B={},{}; exec(open('masse.py').read())
def C(P,n=600): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; return PC(L[k],P[k],axis=0)(np.linspace(0,L[-1],n))
def feld(Ls): m=np.zeros((1024*4,1088*4),np.uint8); cv2.fillPoly(m,[np.round((np.vstack(Ls)+.5)*4*16).astype(np.int32)],255,shift=4); return cv2.resize(m,(1088,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
Q=F; c=lambda k: C(Q[k]); r0=cv2.imread('roh_front.png'); I=r0.astype(np.float32)
A_=np.maximum(feld([c('hem'),c('sideR'),c('armR'),c('shR')[::-1],c('neck')[::-1],c('shL')[::-1],c('armL')[::-1],c('sideL')[::-1]]),feld([c('neck'),c('oben')[::-1]]))
for s in 'LR': A_=np.maximum(A_,feld([c('arm'+s)[::-1],c('in'+s),c('cuf'+s)[::-1],c('out'+s)[::-1]]))
A_=np.maximum(A_,cv2.morphologyEx((A_>.5).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3))).astype(np.float32)*(cv2.erode((A_>.02).astype(np.uint8),np.ones((3,3)))))
g_=cv2.GaussianBlur(r0.astype(np.float32).mean(2),(0,0),.5); hb=np.clip((246-g_)/150,0,1); hb[170:]=0; hb[:, :330]=0; hb[:,770:]=0; A_=np.maximum(A_,hb)   # Kapuze: Umriss direkt aus dem Foto
cv2.imwrite('front.png',(I*A_[...,None]+255*(1-A_[...,None])).clip(0,255).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([I.clip(0,255),A_*255]).astype(np.uint8))
cv2.imwrite('fv.png',(r0*A_[...,None]+255*(1-A_[...,None])).clip(0,255).astype(np.uint8))
V=cv2.resize((255*(r0/255.)**.55).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
for k,f in (('hem',(0,0,255)),('sideL',(0,220,0)),('sideR',(0,220,0)),('armL',(255,80,0)),('armR',(255,80,0)),('inL',(0,160,255)),('inR',(0,160,255)),('outL',(255,0,255)),('outR',(255,0,255)),('cufL',(0,0,255)),('cufR',(0,0,255)),('shL',(255,200,0)),('shR',(255,200,0)),('neck',(0,0,255)),('topf',(0,255,255)),('oben',(0,255,255))): cv2.polylines(V,[np.round(C(Q[k])*2*16).astype(np.int32)],False,f,1,cv2.LINE_AA,4)
for k,q in [(k,v) for k,v in H.items() if k!='FAL']+[('f',v) for v in H['FAL']]: cv2.polylines(V,[np.round(C(q)*2*16).astype(np.int32) if k!='T' else np.round(np.vstack([q,q[:1]])*2*16).astype(np.int32)],False,(0,255,120),1,cv2.LINE_AA,4)
cv2.imwrite('kant_front.png',V[60:1960,340:1840])
