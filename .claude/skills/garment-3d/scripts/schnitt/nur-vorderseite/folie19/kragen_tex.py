# Kragenkarte: Blatt vorn aus dem Foto, Seiten und Rücken aus demselben Stoff; Steg und Unterseite aus Stoff mit weichem Schatten
import os,numpy as np,cv2; from PIL import Image; import gewebe; from farbe import navy,streifen
P=np.load('polo.npz'); TW,TH=int(P['TW']),int(P['TH']); pp=float(P['pp']); rng=np.random.default_rng(5); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
A=np.array(Image.open('tex.png').convert('RGB')).astype(np.float32).mean(-1); uv=np.load('uv.npz') if 0 else None
med=float(np.load('ton.npy')); print('Grundton',med)
Q=gewebe.quilt([np.load('quilt.npy')],1400,1400,seed=33).astype(np.float32).mean(-1); yy,xx=np.mgrid[0:TH,0:TW].astype(np.float32); sp=lambda a: np.where(np.mod(a,2798)>1399,2798-np.mod(a,2798),np.mod(a,2798)).astype(np.float32)
q=cv2.remap(Q,sp(xx/pp*870+90),sp(yy/pp*870+130),cv2.INTER_CUBIC); q=q-cv2.GaussianBlur(q,(0,0),60); q=q/q.std()*0.012
z=rng.normal(0,1,(TH,TW)).astype(np.float32); f=cv2.GaussianBlur(z,(0,0),.9); f/=f.std(); g=cv2.GaussianBlur(np.roll(z,55,0),(0,0),sigmaX=1.6,sigmaY=5); g/=g.std(); L=np.log(med)+q+.020*f+.010*g+.10*np.cos(xx/pp*2*np.pi/.0019)*np.cos(yy/pp*2*np.pi/.0019)
K=cv2.imread('kragen_foto.png').astype(np.float32).mean(-1); K=cv2.GaussianBlur(K,(0,0),2.0); lk=np.log(np.maximum(K,2))
def feld(uv,V):   # Gitterwerte auf die Karte legen
    u=uv[:,0,0]*TW; v=uv[0,:,1]*TH; x0,x1=int(u[0]),int(np.ceil(u[-1])); y0,y1=int(v[0]),int(np.ceil(v[-1])); i=np.interp(np.arange(x0,x1),u,np.arange(len(u))); j=np.interp(np.arange(y0,y1),v,np.arange(len(v))); J,I=np.meshgrid(j,i,indexing='ij'); from scipy.ndimage import map_coordinates as mc; return (slice(y0,y1),slice(x0,x1)),np.stack([mc(V[...,k].astype(float),[I,J],order=1) for k in range(V.shape[2])],-1),I/len(u),J/(len(v)-1)
Ph,WF=P['PH'],P['WF']; M,NB=Ph.shape[:2]; _Lk=P['L']; _al=np.concatenate([np.zeros((M,1)),np.cumsum(np.linalg.norm(np.diff(_Lk,axis=1),axis=2),1)],1); _rO=_al[:,-1:]-_al; V=np.dstack([Ph,np.broadcast_to(WF[:,None],(M,NB)),_rO]); aL,aR=int(P['aL']),int(P['aR'])
for k in range(aL,aR+1): V[k,:,2]=0
for k in range(aL,aL+1): V[k,:,:2]=V[aL-1,:,:2]
s,W,I,J=feld(P['uv_L'],V); br=(s[0].stop-s[0].start)/pp
SR=(s,W[...,3].copy()); px,py=(W[...,0]*3-1050+1).astype(np.float32),(W[...,1]*3+1).astype(np.float32); F=cv2.remap(lk.astype(np.float32),px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
dv=np.minimum(J,1-J)*br; u_=np.arange(F.shape[1])/pp; du=np.minimum(u_,u_[::-1])[None]; d=np.minimum(dv,du); inn=ss(.0015,.006,d)   # Fotokante nicht übernehmen
ok=((inn>.6)&(W[...,2]>.6)&(F>np.log(med)-.5)&(W[...,3]>.019)).astype(np.float32); Fm=np.where(ok>0,F,0).astype(np.float32); bl=lambda a,c: cv2.GaussianBlur(a.astype(np.float32),(0,0),c); FL=bl(Fm,24)/np.maximum(bl(ok,24),1e-3); FH=bl(Fm,5)/np.maximum(bl(ok,5),1e-3); m_=(F[ok>0]).mean()
t=L[s]; wf=(np.clip(W[...,2],0,1)*inn)[:]; add=(0.45*(FL-m_)+0.8*np.clip(FH-FL,-.25,.25)); L[s]=t+np.clip(add,-.35,.35)*wf*(bl(ok,24)>.02)
L[s]-=.13; kante=np.minimum(W[...,3],du); L[s]+=0.20*np.exp(-.5*(kante/.0009)**2)-0.16*np.exp(-.5*((kante-.0027)/.0010)**2)+0.10*np.exp(-.5*((J*br-.002)/.0022)**2)
for k in ('ST','SO','U'):
    s2,_,I,J=feld(P['uv_'+k],np.dstack([P[k][...,0]])); 
    if k=='ST': L[s2]+=float(os.environ.get('PO_ST0','.12'))+float(os.environ.get('PO_ST1','-.14'))*(1-ss(0,.55,J))+.06*ss(.70,.95,J)+0.08*np.exp(-.5*((J-.93)/.06)**2)-0.12*np.exp(-.5*((J-.60)/.012)**2)*0
    if k=='SO': L[s2]-=.45
    if k=='U': L[s2]-=.35*(1-ss(.55,1,J))
lin=lambda c: np.where(c/255<=0.04045,c/255/12.92,((c/255+0.055)/1.055)**2.4); srgb=lambda l: 255*np.where(l<=0.0031308,l*12.92,1.055*np.maximum(l,0)**(1/2.4)-0.055)
C0=navy(np.exp(L)); C0[SR[0]]=streifen(C0[SR[0]],SR[1],np.ones(SR[1].shape),(0.0048,0.0096,0.0145),np.exp(1.0*np.clip(L[SR[0]]+.13-np.log(med),-.6,.12)))
C=srgb(np.clip(lin(C0)*float(os.environ.get('TEE_HELL',1)),0,1)); Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).save('kragen.png')
