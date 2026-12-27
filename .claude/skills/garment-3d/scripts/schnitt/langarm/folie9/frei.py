# Freistellen aus den gemessenen Kanten; im Rückenbild den vom Vorderteil verdeckten Streifen des linken Ärmels aus dem gespiegelten rechten Ärmel ergänzen
import cv2,numpy as np,sys
from scipy.interpolate import PchipInterpolator as PC
F,B={},{}; exec(open('masse.py').read())
def C(P,n=600): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; return PC(L[k],P[k],axis=0)(np.linspace(0,L[-1],n))
def feld(Ls): m=np.zeros((1024*4,1088*4),np.uint8); cv2.fillPoly(m,[np.round((np.vstack(Ls)+.5)*4*16).astype(np.int32)],255,shift=4); return cv2.resize(m,(1088,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
for n,Q in (('front',F),('back',B)):
    I=cv2.imread('roh_%s.png'%n).astype(np.float32); c=lambda k: C(Q[k])
    kr=[c('neck'),c('topb')[::-1]] if n=='back' else [c('neck'),[[656,76],[646,67],[632,58.5]],[[585,63.5],[543,66.5],[500,63.5]],[[454,60]],[[441,66],[430,75]]]
    M=feld([c('hem'),c('sideR'),c('armR'),c('shR')[::-1],c('neck')[::-1],c('shL')[::-1],c('armL')[::-1],c('sideL')[::-1]]); K=feld(kr)
    A_=np.maximum(M,K)
    for s in 'LR': A_=np.maximum(A_,feld([c('arm'+s)[::-1],c('in'+s),c('cuf'+s)[::-1],c('out'+s)[::-1]]))
    A_=np.maximum(A_,cv2.morphologyEx((A_>.5).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3))).astype(np.float32)*(cv2.erode((A_>.02).astype(np.uint8),np.ones((3,3)))))
    if n=='back':
        X,Y=np.meshgrid(np.arange(1088,dtype=np.float32),np.arange(1024,dtype=np.float32)); S=cv2.remap(I,1094-X,Y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        o=C(F['outR'])+[-688.7,1.94]; o=o[np.argsort(o[:,1])]; xo=np.interp(np.arange(1024),o[:,1],o[:,0]); w=(X<xo[:,None]+7)&(Y>370)&(Y<892)   # hier liegt das Vorderteil davor
        w=w.astype(np.float32); R=[];a,b,m=I,S,w   # Überblendung in Frequenzbändern
        for q in (1.5,3,6,12,24): ga,gb=[cv2.GaussianBlur(x,(0,0),q) for x in (a,b)]; gm=cv2.GaussianBlur(cv2.dilate(m,np.ones((int(q*3)|1,)*2)),(0,0),q)[...,None]; R.append((a-ga)*(1-gm)+(b-gb)*gm); a,b=ga,gb
        gm=np.maximum(cv2.GaussianBlur(cv2.dilate(w,np.ones((61,61))),(0,0),16),0)[...,None]; I=sum(R)+a*(1-gm)+b*gm
    cv2.imwrite(n+'.png',(I*A_[...,None]+255*(1-A_[...,None])).clip(0,255).astype(np.uint8)); cv2.imwrite(n+'_rgba.png',np.dstack([I.clip(0,255),A_*255]).astype(np.uint8))
    V=cv2.resize(cv2.imread('roh_%s.png'%n) if n=='front' else I.clip(0,255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    for k,f in (('hem',(0,0,255)),('sideL',(0,160,0)),('sideR',(0,160,0)),('armL',(255,0,0)),('armR',(255,0,0)),('inL',(0,160,255)),('inR',(0,160,255)),('outL',(255,0,255)),('outR',(255,0,255)),('cufL',(0,0,255)),('cufR',(0,0,255)),('shL',(200,120,0)),('shR',(200,120,0)),('neck',(0,0,255)),('topf' if n=='front' else 'topb',(0,0,255))): cv2.polylines(V,[np.round(C(Q[k])*2*16).astype(np.int32)],False,f,1,cv2.LINE_AA,4)
    cv2.imwrite('kant_%s.png'%n,V[60:1920,300:1880])
    r0=cv2.imread('roh_%s.png'%n).astype(np.float32); cv2.imwrite('fv.png' if n=='front' else 'fh.png',(r0*A_[...,None]+255*(1-A_[...,None])).clip(0,255).astype(np.uint8))
