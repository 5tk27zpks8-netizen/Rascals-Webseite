import cv2,numpy as np
from scipy.interpolate import PchipInterpolator as PC
F,B={},{}; exec(open('masse.py').read())
def C(P,n=600): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; return PC(L[k],P[k],axis=0)(np.linspace(0,L[-1],n))
o=[]
for n,Q in (('front',F),('back',B)):
    a=cv2.imread('roh_%s.png'%n).astype(np.float32); V=(np.clip((a-8)/110,0,1)*255); V=cv2.resize(V,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC).clip(0,255).astype(np.uint8)
    for k,f in (('hem',(0,0,255)),('sideL',(0,200,0)),('sideR',(0,200,0)),('armL',(255,0,0)),('armR',(255,0,0)),('inL',(0,160,255)),('inR',(0,160,255)),('outL',(255,0,255)),('outR',(255,0,255)),('cufL',(0,0,255)),('cufR',(0,0,255)),('shL',(200,120,0)),('shR',(200,120,0)),('neck',(0,0,255)),*((('kaL',(0,200,255)),('kaR',(0,200,255)),('zipL',(0,0,255)),('zipR',(0,0,255)),('pasL',(0,255,255)),('pasR',(0,255,255)),('cufhL',(0,200,0)),('cufhR',(0,200,0))) if n=='front' else (('topb',(0,200,255)),('pas',(0,255,255))))): cv2.polylines(V,[np.round((C(Q[k])+.5)*2*16).astype(np.int32)],False,f,2,cv2.LINE_AA,4)
    o.append(V[0:2048,240:1920])
cv2.imwrite('kant.png',np.hstack(o))
