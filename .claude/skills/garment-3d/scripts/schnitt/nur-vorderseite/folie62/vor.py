# Folie 62: getragene Katalogfotos auf den begradigten Schnitt verziehen (gleiches Gitter wie die Form), Drucke als eigene Abziehbilder
import cv2,numpy as np,json,os
from PIL import Image
from scipy.interpolate import griddata
H,W=1024,1088
if not os.path.exists('front_rgba.png'):
    for n in ('front','back'): Image.fromarray(np.full((H,W,4),255,np.uint8)).save(n+'_rgba.png')
_s=open('form.py').read(); exec(_s[:_s.index('# ---- Aufblasen')])
p=cv2.imread('../kfol/62_8.png').astype(np.float32); json.dump(dict(s=1,tx=0,ty=0),open('lage.json','w'))
d=lambda Q,k,n=160: C(Q[k])(np.linspace(0,1,n))
def umriss(Q): return np.vstack([d(Q,'hem'),d(Q,'sideR'),d(Q,'armR'),d(Q,'shR')[::-1],d(Q,'neck')[::-1],d(Q,'shL')[::-1],d(Q,'armL')[::-1],d(Q,'sideL')[::-1]])
def arm(Q,s): return np.vstack([d(Q,'arm'+s)[::-1],d(Q,'in'+s),d(Q,'cuf'+s)[::-1],d(Q,'out'+s)[::-1]])
def fl(P,h,w,k=1): m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[np.round(((P+.5)*k-.5)*16).astype(np.int32)],255,lineType=cv2.LINE_AA,shift=4); return m
def fuell(b,m,r):   # alles außerhalb des Stoffs aus dem nächsten Stoffpunkt
    f=cv2.erode((m>127).astype(np.uint8),cv2.getStructuringElement(2,(2*r+1,2*r+1)),borderValue=1)>0; ix=cv2.distanceTransformWithLabels((~f).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; y,x=np.where(f); lut=np.zeros((ix.max()+1,3),np.float32); lut[ix[y,x]]=b[y,x]; g=np.where(f[...,None],b,lut[ix]); w=(~f)[...,None]; return np.where(w,cv2.GaussianBlur(g,(0,0),1.2),g)
h0,w0=p.shape[:2]
def zieh(teile,ks):   # teile: (Bild gefüllt, Gitter Foto, Gitter Ziel, Umriss Ziel)
    o=np.zeros((H*ks,W*ks,3),np.float32); A=np.zeros((H*ks,W*ks),np.float32); yy,xx=np.mgrid[0:H*ks,0:W*ks].astype(np.float32); gx,gy=(xx+.5)/ks-.5,(yy+.5)/ks-.5
    for b,Pf,Pz,U in teile:
        m=fl(U,H*ks,W*ks,ks); dk=cv2.dilate(m,np.ones((9,9)))>0; q=Pz.reshape(-1,2); z=np.stack([griddata(q,Pf.reshape(-1,2)[:,i],(gx[dk],gy[dk]),method='linear') for i in (0,1)],1); nn=np.stack([griddata(q,Pf.reshape(-1,2)[:,i],(gx[dk],gy[dk]),method='nearest') for i in (0,1)],1); z=np.where(np.isfinite(z),z,nn).astype(np.float32)
        X=np.zeros(m.shape,np.float32); Y=X.copy(); X[dk],Y[dk]=z[:,0],z[:,1]; r=cv2.remap(b,X,Y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); w=(m/255.)[...,None]; o=np.where(A[...,None]>.5,o,np.where(dk[...,None],r,o)); A=np.maximum(A,w[...,0])
    return o.clip(0,255),A
g3=lambda Q: rumpf(Q)
# Stoff: Grauton, Schatten angehoben (im Foto 0 bis 5 von 255), JPEG-Blöcke in den Schatten weich
def ton(q):
    y=q.mean(2); g=cv2.GaussianBlur(y,(0,0),2.6); t=17*(np.hypot(g,2.0)/17)**.62; w=ss(7.0,12.0,cv2.GaussianBlur(t,(0,0),3)); t=cv2.GaussianBlur(t,(0,0),2.4)*(1-w)+t*w; t=t+(cv2.GaussianBlur(y,(0,0),.5)-g).clip(-6,6)*.75*w; return np.repeat(t[...,None],3,2).astype(np.float32)
# Druckmasken im Foto
sat=p.max(2)-p.min(2); mb=np.zeros((h0,w0),np.uint8); q=((p.max(2)>30)|(sat>9)).astype(np.uint8); mb[62:606,714:1046]=q[62:606,714:1046]; mb[:,714:745]&=(p.max(2)>34).astype(np.uint8)[:,714:745]
mb[455:545,704:760]=1; mb=cv2.morphologyEx(cv2.dilate(mb,np.ones((5,5),np.uint8)),cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(41,41))); lx0,ly0,lx1,ly1=308,340,386,390; mf=np.zeros((h0,w0),np.uint8); mf[ly0:ly1,lx0:lx1]=cv2.dilate((p.mean(2)[ly0:ly1,lx0:lx1]>30).astype(np.uint8),np.ones((9,9),np.uint8))
def leer(q,m):   # Druck aus der Umgebung schließen
    L=np.log(q[...,0]); w=(1-cv2.dilate(m,np.ones((5,5),np.uint8))).astype(np.float32); R_=None
    for z in (70,35,16,8): s_=cv2.GaussianBlur(w,(0,0),z); v_=cv2.GaussianBlur(L*w,(0,0),z)/np.maximum(s_,1e-4); k=np.clip((s_-.03)/.3,0,1); R_=v_ if R_ is None else R_*(1-k)+v_*k
    a_=np.clip(cv2.GaussianBlur(cv2.dilate(m,np.ones((5,5),np.uint8)).astype(np.float32),(0,0),2.5)*1.6,0,1); return np.repeat(np.exp(L*(1-a_)+R_*a_)[...,None],3,2).astype(np.float32)
um=lambda m,r: fl(m,h0,w0)
st=ton(p)
def vorn(b): return [(fuell(b,fl(umriss(FP),h0,w0),4),g3(FP),g3(F),umriss(F))]+[(fuell(b,fl(arm(FP,s),h0,w0),5),aermel(FP,s),aermel(F,s),arm(F,s)) for s in 'LR']
def hint(b,arm_): return [(fuell(b,fl(umriss(BP),h0,w0),4),g3(BP),g3(B),umriss(B))]+[(t[0],t[1],mir(t[2].reshape(-1,2),c).reshape(t[2].shape),mir(t[3],c)) for t in arm_[1:]]
# erst füllen (Hintergrund raus), dann Druck schließen: Hintergrund ist heller und darf nicht einfließen
def stoffbild(b,m,U): g=fuell(b,fl(U,h0,w0),4); return leer(g,m)
Vv=vorn(st); Vv[0]=(stoffbild(st,mf,umriss(FP)),)+Vv[0][1:]; Vh=hint(st,Vv); Vh[0]=(stoffbild(st,mb,umriss(BP)),)+Vh[0][1:]
R,A=zieh(Vv,1); R2,_=zieh(Vv,2); Rb,Ab=zieh(Vh,1); Rb2,_=zieh(Vh,2); M3=lambda m: np.repeat(m[...,None].astype(np.float32),3,2)
sch=lambda n,X,A_: (cv2.imwrite(n+'.png',(X*A_[...,None]+255*(1-A_[...,None])).astype(np.uint8)),cv2.imwrite(n+'_rgba.png',np.dstack([X,A_*255]).astype(np.uint8)))
sch('front',R,A); sch('back',Rb,Ab); cv2.imwrite('front_leer.png',R.astype(np.uint8)); cv2.imwrite('back.png',Rb.astype(np.uint8)); np.save('front2.npy',R2[...,0]); np.save('back2.npy',Rb2[...,0])
np.save('printmask_front.npy',zieh([(M3(mf),)+Vv[0][1:]],1)[0][...,0]); np.save('printmask_back.npy',zieh([(M3(mb),)+Vh[0][1:]],1)[0][...,0])
rn=np.random.default_rng(5); no=lambda z_: (lambda z:z/z.std())(cv2.GaussianBlur(rn.normal(0,1,(H,W)).astype(np.float32),(0,0),z_)); np.save('quilt.npy',np.repeat((0.016*no(.8)+0.012*no(2.2)+0.010*no(9))[...,None],3,2).astype(np.float32))
# Katalogfotos auf gleicher Fläche, nur für den Vergleich
Ro,_=zieh(vorn(p),1); Rh,_=zieh(hint(p,vorn(p)),1); cv2.imwrite('katalog-vorn.png',(Ro*A[...,None]+255*(1-A[...,None])).astype(np.uint8)); cv2.imwrite('katalog-hinten.png',(Rh*Ab[...,None]+255*(1-Ab[...,None])).astype(np.uint8))
# ---- Drucke: im Foto freistellen, Lage als gerade Abbildung (ohne Verzug) aus dem Gitter
def lage(Pf,Pz,k,ms):
    x0,y0,x1,y1=k; f=Pf.reshape(-1,2); z=Pz.reshape(-1,2); m=(f[:,0]>x0)&(f[:,0]<x1)&(f[:,1]>y0)&(f[:,1]<y1); ax=np.polyfit(f[m,0],z[m,0],1); ay=np.polyfit(f[m,1],z[m,1],1); print('Druck Maßstab',ax[0],ay[0]); mx_,my_=(x0+x1)/2-.5,(y0+y1)/2-.5; q_=ms; ax,ay=(q_,np.polyval(ax,mx_)-q_*mx_),(q_,np.polyval(ay,my_)-q_*my_); g_=lambda a,v: a[0]*v+a[1]; return dict(x0=float(g_(ax,x0-.5)),x1=float(g_(ax,x1-.5)),y0=float(g_(ay,y0-.5)),y1=float(g_(ay,y1-.5)))
J={'front':lage(FP and g3(FP),g3(F),(lx0,ly0,lx1,ly1),1.07)}
# Brustlogo: sauberes Vereinslogo aus Folie 61 (dasselbe Zeichen, größeres Foto), Breite und Lage zur Mitte aus dem Foto
_l=cv2.imread('logo61.png',-1); _y,_x=np.where(_l[...,3]>60); _s=66.6*1.17/(_x.max()-_x.min()); _cx,_cy=(J['front']['x0']+J['front']['x1'])/2-21,(J['front']['y0']+J['front']['y1'])/2; _mx,_my=(_x.max()+_x.min())/2,(_y.max()+_y.min())/2; J['front']=dict(x0=float(_cx-_mx*_s),x1=float(_cx+(_l.shape[1]-_mx)*_s),y0=float(_cy-_my*_s),y1=float(_cy+(_l.shape[0]-_my)*_s)); cv2.imwrite('decal_front.png',_l)
X0_,Y0_,X1_,Y1_=708,52,1052,612; J['back']=lage(g3(BP),g3(B),(X0_,Y0_,X1_,Y1_),.90); J['back']['y0']+=40; J['back']['y1']+=40; r=p[Y0_:Y1_,X0_:X1_]; k=6
R6=cv2.resize(r,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4); R6=R6+.9*(R6-cv2.GaussianBlur(R6,(0,0),4.2)); R6=cv2.bilateralFilter(R6.clip(0,255),9,13,3)
_e=cv2.GaussianBlur(cv2.morphologyEx(p.max(2),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(13,13))),(0,0),2.5)[Y0_:Y1_,X0_:X1_].clip(4,24); fs=cv2.resize(np.repeat(_e[...,None],3,2),None,fx=k,fy=k); m=np.maximum(R6.max(2)-fs[...,0]-3,0); al=np.clip((m-3)/36,0,1); al=al*al*(3-2*al); bgc=np.array([12.,11.,11.],np.float32); C_=((R6-bgc*(1-al[...,None]))/np.maximum(al[...,None],.14)).clip(0,255)
z_=cv2.resize(cv2.GaussianBlur(cv2.dilate(mb,np.ones((5,5),np.uint8))[Y0_:Y1_,X0_:X1_].astype(np.float32),(0,0),2),None,fx=k,fy=k); al*=z_.clip(0,1); hh,ww=al.shape; ra=np.minimum(np.minimum(np.arange(ww),np.arange(ww)[::-1])[None],np.minimum(np.arange(hh),np.arange(hh)[::-1])[:,None]); al*=np.clip((ra-6)/60.,0,1)
al[int((430-Y0_)*k):,int((1033.5-X0_)*k):]=0; _q=(slice(int((528-Y0_)*k),None),slice(int((972-X0_)*k),int((990-X0_)*k))); al[_q]*=np.clip((al[_q]-.3)/.4,0,1); cv2.imwrite('decal_back.png',np.dstack([C_,al*255]).astype(np.uint8)); json.dump(J,open('decal.json','w')); print(J)
o=12*(1-al[...,None])+C_*al[...,None]; cv2.imwrite('b2.png',np.hstack([cv2.resize(r,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),cv2.resize(o,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)]).clip(0,255))
o=np.hstack([cv2.imread('front.png'),cv2.imread('back.png')]); cv2.imwrite('g1.png',np.clip(o*4.,0,255).astype(np.uint8))
K=p.copy()
for Q,nm in ((FP,1),(BP,2)):
    for k,P in Q.items(): cv2.polylines(K,[np.round(d(Q,k)*16).astype(np.int32)],False,(0,255,0) if k[:2]!='ar' else (0,160,255),1,cv2.LINE_AA,4)
cv2.imwrite('g2.png',cv2.resize((255*(K.clip(0,255)/255.)**.45).astype(np.uint8),None,fx=2,fy=2,interpolation=3))
