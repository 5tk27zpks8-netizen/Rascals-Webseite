# Freistellen direkt gegen den hellen Grund (Druck innen zählt zum Stoff), dazu Kontrollbild mit allen Kanten
import cv2,numpy as np
from scipy.interpolate import PchipInterpolator as PC
F,B={},{}; exec(open('masse.py').read())
def C(P,n=600): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; return PC(L[k],P[k],axis=0)(np.linspace(0,L[-1],n))
for n,Q in (('front',F),('back',B)):
    I=cv2.imread('roh_%s.png'%n); g=cv2.GaussianBlur(I.astype(np.float32).mean(2),(0,0),.8); G=cv2.resize(g,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); c,_=cv2.findContours((G<118).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(c,key=cv2.contourArea); m=np.zeros(G.shape,np.uint8); cv2.fillPoly(m,[c],255); M=cv2.resize(cv2.GaussianBlur(m,(0,0),2.),(1088,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    # Randpixel tragen noch hellen Grund: Farbe von innen nach außen ziehen
    from scipy.ndimage import distance_transform_edt as edt
    ix=edt(cv2.erode((M>.98).astype(np.uint8),np.ones((3,3)))==0,return_distances=False,return_indices=True); J=I[ix[0],ix[1]].astype(np.float32); cv2.imwrite(n+'.png',(J*M[...,None]+255*(1-M[...,None])).astype(np.uint8)); cv2.imwrite(n+'_rgba.png',np.dstack([J,M*255]).astype(np.uint8)); cv2.imwrite('fv.png' if n=='front' else 'fh.png',(J*M[...,None]+255*(1-M[...,None])).astype(np.uint8))
    V=cv2.resize((np.clip((I.astype(np.float32)-10)/60,0,1)**.7*255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); L=[(Q[k],f) for k,f in (('hem',(0,0,255)),('sideL',(0,200,0)),('sideR',(0,200,0)),('armL',(255,0,0)),('armR',(255,0,0)),('inL',(0,160,255)),('inR',(0,160,255)),('outL',(255,0,255)),('outR',(255,0,255)),('cufL',(0,0,255)),('cufR',(0,0,255)),('shL',(200,120,0)),('shR',(200,120,0)),('neck',(0,0,255)))]
    L+=[(H[k][:,:2],(0,255,255)) for k in ('Al','Ar','Bl','Br','AUl','AUr','T')]+[(H[k][:,1:3],(255,255,0)) for k in ('WL','WR')] if n=='front' else [(H['HU'],(0,255,255)),(H['RIMh'],(255,255,0))]
    for P,f in L: cv2.polylines(V,[np.round((C(P)+.5)*2*16).astype(np.int32)],False,f,1,cv2.LINE_AA,4)
    cv2.imwrite('kant_%s.png'%n,V[60:1920,290:1880])
