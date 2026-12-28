# Rückendruck: Buchstaben als glatte Vektorkontur aus dem Foto, Helm aus dem freigestellten Katalogmotiv, Farben nach Foto
import numpy as np, cv2, json
from PIL import Image
J=json.load(open('decal.json'))['back']; x0,x1,y0,y1=[J[k] for k in ('x0','x1','y0','y1')]; O=np.array(Image.open('../ov/decal_back.png')).astype(np.float32); H,W=O.shape[:2]; M=12
I=np.array(Image.open('back.png').convert('RGB')).astype(np.float32); m=np.load('printmask_back.npy')>0.5; n,lab,st,ce=cv2.connectedComponentsWithStats(m.astype(np.uint8))
L=[i for i in range(1,n) if st[i][4]>1500 and st[i][1]+st[i][3]<340 and st[i][1]>150]; print('Buchstaben',len(L)); 
Y=I.mean(-1); hi=np.median(Y[np.isin(lab,L)]); a=np.clip((Y-30)/(hi-30),0,1); k=cv2.dilate(np.isin(lab,L).astype(np.uint8),np.ones((5,5)))>0; a=a*k
P=6; b=cv2.resize(a[y0-P:y1+P,x0-P:x1+P],None,fx=M,fy=M,interpolation=cv2.INTER_LANCZOS4); b=cv2.GaussianBlur(b,(0,0),M*0.4)
cs,h=cv2.findContours((b>0.5).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); c=np.zeros(b.shape,np.uint8)
def ecken(k):   # Polygon, danach jede Kante als Ausgleichsgerade und neu geschnitten
    k=k[:,0].astype(float); q=cv2.approxPolyDP(k.astype(np.int32)[:,None],M*0.85,True)[:,0]; ix=[int(np.argmin(np.hypot(*(k-p).T))) for p in q]; G=[]
    for i in range(len(ix)):
        s,e=ix[i],ix[(i+1)%len(ix)]; seg=k[s:e+1] if e>s else np.vstack([k[s:],k[:e+1]]); t=max(1,int(len(seg)*0.18)); seg=seg[t:-t] if len(seg)>3*t+3 else seg; mu=seg.mean(0); _,_,vt=np.linalg.svd(seg-mu,full_matrices=False) if len(seg)>2 else (0,0,np.array([seg[-1]-seg[0]])/max(np.hypot(*(seg[-1]-seg[0])),1)); G.append((mu,vt[0]))
    R=[]
    for i in range(len(G)):
        (p,d),(r,e)=G[i-1],G[i]; D=d[0]*e[1]-d[1]*e[0]; x=p+d*(((r-p)[0]*e[1]-(r-p)[1]*e[0])/D) if abs(D)>0.15 else q[i]; R.append(x if np.hypot(*(x-q[i]))<M*1.6 else q[i])
    return np.round(np.array(R)*16).astype(np.int32)
for i,q in enumerate(cs):
    if cv2.contourArea(q)>M*M*6: cv2.fillPoly(c,[ecken(q)],255 if h[0][i][3]<0 else 0,shift=4)
c=cv2.GaussianBlur(c.astype(np.float32)/255,(0,0),M*0.12)[P*M:-P*M,P*M:-P*M]; A=cv2.resize(c,(W,H),interpolation=cv2.INTER_AREA)
# Helm: nur das Motiv (reines Weiß oder Farbe), Fotorest verwerfen
rgb=O[...,:3]; y=np.arange(H)[:,None]; sat=rgb.max(-1)-rgb.min(-1); mot=((rgb.min(-1)>=251)|(sat>30))&(O[...,3]>120)&(y>int(0.40*H)); mot=cv2.morphologyEx(mot.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7))); n,l2,s2,_=cv2.connectedComponentsWithStats(mot); mot=(l2==1+np.argmax(s2[1:,4])).astype(np.uint8); mot=cv2.morphologyEx(mot,cv2.MORPH_CLOSE,np.ones((9,9)))
fl=1-mot; n,l3,s3,_=cv2.connectedComponentsWithStats(fl); 
for i in range(1,n):
    if s3[i][4]<9000: mot[l3==i]=1     # kleine Löcher im Gitter sind Weiß
hm=cv2.GaussianBlur(mot.astype(np.float32),(0,0),1.6); hm=np.clip((hm-0.5)*2+0.5,0,1)
Q={'weiss':(255,255,255),'rot':(231,23,28),'navy':(37,41,83),'blau':(58,70,150)}; Z={'weiss':(253,253,253),'rot':(229,8,12),'navy':(9,21,46),'blau':(50,68,110)}
src=np.where((mot>0)[...,None]&(sat<=30)[...,None],255,rgb); d=np.stack([np.linalg.norm(src-np.array(Q[k]),axis=2) for k in Q],-1); w=np.exp(-(d/38)**2)+1e-9; w/=w.sum(-1,keepdims=True)
xx=np.arange(W)[None]; r_=w[...,1]*(xx>0.585*W); w[...,1]-=r_; w[...,2]+=r_
col=(w[...,None]*np.array([Z[k] for k in Q])).sum(2); r=np.random.default_rng(2).normal(0,1,(H,W)).astype(np.float32); r=cv2.GaussianBlur(r,(0,0),1.4); r/=r.std(); g2=cv2.GaussianBlur(np.random.default_rng(3).normal(0,1,(H,W)).astype(np.float32),(0,0),7); g2/=g2.std()
hel=np.array([229,229,231])[None,None]*(1+0.012*r+0.010*g2)[...,None]; up=(y<0.55*H)&(hm<0.02); out=np.where((hm>0)[...,None],col*(1+0.010*r[...,None]),hel); al=np.maximum(hm,A)
Image.fromarray(np.dstack([out,al*255]).clip(0,255).astype(np.uint8)).save('decal_back.png'); v=(out*al[...,None]+28*(1-al[...,None])).clip(0,255).astype(np.uint8); f=cv2.resize(I[y0:y1,x0:x1],(W,H),interpolation=cv2.INTER_CUBIC).clip(0,255).astype(np.uint8); Image.fromarray(np.hstack([f,v])).resize((W,H//2)).save('b.png')
