# Form und Kamera an den Umriss des Katalogfotos anpassen: python3 fit.py 600 (Arbeitsordner GARMENT_WORK mit cap_geo.py, Foto in FIT_FOTO)
import numpy as np, os, cv2, json, sys, io, contextlib
from PIL import Image
from scipy.optimize import differential_evolution
os.environ['CAP_A']='0.0885'
W=os.environ['GARMENT_WORK'].rstrip('/')+'/'
src=open(W+'cap_geo.py').read(); src=src[:src.index("# Schnittteil des Schirms")]; code=compile(src,'geo','exec')
R=240; im=Image.open(os.environ['FIT_FOTO']).convert('RGB').resize((R,R),Image.LANCZOS); a=np.array(im).astype(int)
m=(a.sum(2)<560).astype(np.uint8); m[:int(R*.38)]=0; m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8); c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); m=cv2.drawContours(np.zeros_like(m),c,-1,1,-1)
q=lambda x,y:np.array([(x-10)/880*R,(y-10)/880*R]); top=q(580,374)
b=q(545,350); e=q(618,374); m[int(b[1]):int(e[1]),int(b[0]):int(e[0])]=0          # Knopf weg
DT=cv2.distanceTransform(m,cv2.DIST_L2,3)+cv2.distanceTransform(1-m,cv2.DIST_L2,3)
K=['CAP_BF','CAP_BB','CAP_H','CAP_N','CAP_FRONT_N','CAP_BACK_N','CAP_BRIM_AL','CAP_BRIM_P','CAP_LB','CAP_BEND','CAP_TILT','CAP_BIEGE_N','az','el','roll','sc','tx','ty']
B=[(.094,.110),(.090,.108),(.095,.128),(2.0,2.7),(.3,1.3),(-.3,.7),(60,84),(1.8,2.25),(.06,.086),(4.2,12),(-.0005,.03),(1.3,3.0),(-62,-20),(-22,12),(-8,8),(R*3.0,R*4.6),(R*.4,R*.75),(R*.7,R*1.0)]
def pro(P,p):
    az,el,ro=np.radians([p[12],p[13],p[14]]); x=np.cos(az)*P[...,0]-np.sin(az)*P[...,1]; y=np.sin(az)*P[...,0]+np.cos(az)*P[...,1]
    v=P[...,2]*np.cos(el)+y*np.sin(el); u=x*np.cos(ro)-v*np.sin(ro); v=x*np.sin(ro)+v*np.cos(ro)
    return np.stack([p[16]+u*p[15],p[17]-v*p[15]],-1)
def geo(p):
    for k,v in zip(K[:12],p): os.environ[k]=str(v)
    g={}; exec(code,g); return g['P'],g['BP']
def ras(p):
    P,BP=geo(p); o=np.zeros((R,R),np.uint8)
    for X in (P,BP):
        q_=np.round(pro(X,p)).astype(int).reshape(-1,2); ok=((q_>=0)&(q_<R)).all(1); o[q_[ok,1],q_[ok,0]]=1
    return cv2.morphologyEx(o,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),P,BP
LM=[((0,0),q(222,683)),((1,1),q(828,773))]
def cost(p):
    o,P,BP=ras(p); d=o!=m; c=(d*(1+np.minimum(DT,12))).sum()/m.sum()
    t=pro(P[-1].mean(0),p); c+=0.02*np.linalg.norm(t-top)
    j=pro(BP[0,[0,-1]],p); jj=j[np.argmax(j[:,0])]; c+=0.02*np.linalg.norm(jj-q(680,752))
    # Kronenansatz vorn links am Umriss
    s=pro(P[0],p); c+=0.02*np.min(np.linalg.norm(s-q(222,680),axis=1))+0.02*np.min(np.linalg.norm(s-q(828,773),axis=1))
    return c+0.1*abs(p[14])/8+20*max(0,abs(p[0]+p[1]-.199)-.001)
if __name__=='__main__':
    r=differential_evolution(cost,B,maxiter=int(sys.argv[1]),popsize=8,workers=4,updating='deferred',seed=7,tol=1e-6,polish=False,callback=lambda x,convergence=0:None)
    p=r.x; o,P,BP=ras(p); print('Kosten %.4f IoU %.4f'%(r.fun,(o&m).sum()/(o|m).sum())); print({k:round(float(v),4) for k,v in zip(K,p)}); json.dump(dict(zip(K,map(float,p))),open(W+'fit.json','w'))
    k=4; V=np.array(im.resize((R*k,R*k),Image.LANCZOS)); 
    for X,col in ((P,(0,220,120)),(BP,(255,160,0))):
        for L in list(X[::X.shape[0]//10])+[X[-1]]+list(np.moveaxis(X,0,1)[::X.shape[1]//12]): cv2.polylines(V,[np.round(pro(L,p)*k).astype(np.int32)],False,col,1,cv2.LINE_AA)
    Image.fromarray(np.hstack([np.array(im.resize((R*k,R*k),Image.LANCZOS)),V])[int(R*k*.33):]).save(W+'fit.png')
