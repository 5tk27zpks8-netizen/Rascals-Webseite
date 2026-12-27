# Katalogfoto freistellen: Umriss aus den gemessenen Kanten (die Vorlage ist zackig ausgeschnitten), fehlender Saum unten ergänzt
import cv2,numpy as np,json
F,B={},{}; mir=lambda P,c: np.array(P,float)*[-1,1]+[c,0]; exec(open('masse.py').read())
from scipy.interpolate import PchipInterpolator as PC
def ku(P,n=200): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; k=np.r_[True,np.diff(L)>1e-6]; return PC(L[k],P[k])(np.linspace(0,L[-1],n))
p=cv2.imread('roh_7.png')[...,:3].astype(np.float32); s,tx,ty=_s,_tx,_ty; json.dump(dict(s=s,tx=tx,ty=ty),open('lage.json','w'))
bg=np.median(np.r_[p[:40,:60].reshape(-1,3),p[:40,-60:].reshape(-1,3)],0); print('Hintergrund',bg)
a=(np.abs(p-bg).max(2)>95); a=cv2.morphologyEx(a.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5))); a[:6]=0 if 0 else a[:6]
n,l,st,_=cv2.connectedComponentsWithStats(a); a=l==1+int(np.argmax(st[1:,4])); fl=cv2.erode(a.astype(np.uint8),np.ones((5,5)),borderValue=1)>0
ix=cv2.distanceTransformWithLabels((~fl).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; yy,xx=np.where(fl); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[yy,xx]]=p[yy,xx]; f=np.where(fl[...,None],p,lut[ix])
_u=cv2.GaussianBlur(np.repeat(f[579:585].mean(0,keepdims=True),5,0),(0,0),5)[2:3]; _t=f[534:568]-cv2.GaussianBlur(f[534:568],(0,0),5)
f=np.vstack([f,np.repeat(_u,34,0)+_t]); f[577:590]=f[577:590]*.35+.65*cv2.GaussianBlur(f,(0,0),sigmaX=2.5,sigmaY=.6)[577:590]   # unter dem Bildrand: Stoffton weiterführen
M=np.float32([[s,0,tx+.5*s-.5],[0,s,ty+.5*s-.5]]); R=cv2.warpAffine(f,M,(1088,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,255)
A=np.zeros((1024*4,1088*4),np.uint8); top=np.array(B['topb'])
U=np.vstack([ku(F['shL']),[F['NL']],[F['topf'][0]],ku(B['topb']),[F['NR']],ku(F['shR']),ku(F['outR']),ku(F['cufR']),ku(F['sideR'][F['sideR'][:,1]>=F['cufR'][-1][1]-1e-6])[::-1],ku(F['hem'])[::-1],ku(F['sideL'][F['sideL'][:,1]>=F['cufL'][-1][1]-1e-6]),ku(F['cufL'])[::-1],ku(F['outL'])[::-1]])
cv2.fillPoly(A,[np.round((U*4+1.5)*16).astype(np.int32)],255,shift=4); A=cv2.resize(A,(1088,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
O=R*A[...,None]+bg*(1-A[...,None]); cv2.imwrite('front.png',O.clip(0,255).astype(np.uint8)); cv2.imwrite('front_rgba.png',np.dstack([R,A*255]).astype(np.uint8))
# Kontrolle: Kanten auf dem Foto
g=lambda q:(255*(q.clip(0,255)/255)**.5).astype(np.uint8); W=cv2.resize(g(cv2.warpAffine(p,M,(1088,1024),borderValue=(bg*1).tolist())),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
for k in ('hem','sideL','sideR','armL','armR','cufL','cufR','outL','outR','shL','shR','neck','topf'): cv2.polylines(W,[np.round((ku(F[k])*2+.5)*16).astype(np.int32)],False,(0,200,0) if k[:3]!='arm' else (0,120,255),1,cv2.LINE_AA,4)
cv2.polylines(W,[np.round((ku(B['topb'])*2+.5)*16).astype(np.int32)],False,(255,120,0),1,cv2.LINE_AA,4); cv2.imwrite('n1.png',W[80:2000,100:2060]); cv2.imwrite('n2.png',g(O))
