# Fotos für die Textur: Druck und Nähte herausgerechnet (Nähte werden scharf neu gezeichnet), Licht teilweise geebnet, Stoffbild als Flickenteppich
import numpy as np, cv2, os
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
import gewebe
_q=open('form.py').read(); exec(_q[:_q.index('# ---- Raster')]); E=lambda k,d: float(os.environ.get(k,d))
bl=lambda A,s: cv2.GaussianBlur(A.astype(np.float32),(0,0),s)
def fuell(L,w,qs):
    R=None
    for q in qs: s=bl(w,q); v=np.stack([bl(L[...,c]*w,q) for c in range(3)],-1)/np.maximum(s,1e-4)[...,None]; k=np.clip((s-0.03)/0.3,0,1)[...,None]; R=v if R is None else R*(1-k)+v*k
    return R
NZ=np.load('naht.npz'); PR=[]; out={}
for n,Q in (('front',F),('back',B)):
    I=np.array(Image.open(n+'.png').convert('RGB')).astype(np.float32); a=mask(n); H,W=a.shape; yy_,xx_=np.mgrid[0:H,0:W]; good=cv2.erode(a.astype(np.uint8),cv2.getStructuringElement(2,(7,7)))>0; ix=edt(~good,return_distances=False,return_indices=True); I=I[ix[0],ix[1]]; L=np.log(np.maximum(I,6)); _y=L.mean(-1,keepdims=True); L=np.stack([bl(L[...,c]-_y[...,0],7) for c in range(3)],-1)+bl(_y[...,0],3.0)[...,None]; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    pm=cv2.dilate((np.load('printmask_'+n+'.npy')>.5).astype(np.uint8),cv2.getStructuringElement(2,(17,17)))>0
    pm=cv2.morphologyEx(pm.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9)))>0
    sm=np.zeros((H,W),np.uint8); li=lambda P,t: cv2.polylines(sm,[np.round(np.array(P)*16).astype(np.int32)],False,1,thickness=t,shift=4)
    band=np.zeros((H,W),bool)
    for k in 'rLR': z=NZ[n+'_'+k]; li(z-[0,3],11); yn=np.interp(xx[0],z[:,0],z[:,1]); lo,hi=z[0,0]-10,z[-1,0]+10; band|=(xx>=lo)&(xx<=hi)&(yy>yn)&(yy>815)
    for s in 'LR': li(Q['arm'+s],13) if n=='back' else None   # vorn ist das keine Naht, sondern die Falte an der Schulter: bleibt
    hk=np.zeros((H,W),np.uint8)   # Kapuze verdeckt den Rumpf: dort für den Rumpf auffüllen, für die Kapuze selbst bleibt das Foto
    sm=sm>0
    frei=good&~pm&~sm&~band; m=np.clip(bl(pm,1.6)*1.3,0,1)[...,None]
    out[n]=(L,good,pm,sm,band,frei,m)
_r=np.random.default_rng(4); _n=lambda q,qy=None: (lambda z:z/z.std())(cv2.GaussianBlur(_r.normal(0,1,(1000,1000)).astype(np.float32),(0,0),sigmaX=q,sigmaY=qy or q))
QU=np.repeat((.020*_n(.8)+.014*_n(1.8,2.6)+.006*_n(5)+.003*_n(14))[...,None],3,2).astype(np.float32); np.save('quilt.npy',QU)   # feiner Sweatstoff: im Foto (608 Pixel breit) nicht aufgelöst, daher nur Korn
sp=lambda n_: np.pad(QU,((0,60),(0,100),(0,0)),mode='reflect')
for n,(L,good,pm,sm,band,frei,m) in out.items():
    H,W=pm.shape; G=np.ascontiguousarray(sp(0)[:H,:W] if n=='front' else sp(0)[::-1,::-1][:H,:W])
    L1=L*(1-m)+(fuell(L,good&~pm,(50,24,10,5))+G)*m                       # ohne Druck
    ms=np.clip(bl(sm,1.4)*1.25,0,1)[...,None]; L2=L1*(1-ms)+(fuell(L1,good&~sm&~band,(40,20,9,5))+G)*ms; bw=fuell(L1,good&~sm&band,(30,16,8)); mb=np.clip(bl(band,1.2),0,1)[...,None]; L3=L2*(1-mb)+bw*mb   # Bund: nur Helligkeitsverlauf, Rippen zeichnet textur.py
    aa=good.astype(np.float32); med=np.median(L3[good],0); br=np.stack([bl(L3[...,c]*aa,34) for c in range(3)],-1)/np.maximum(bl(aa,34),1e-3)[...,None]; g=(br-med).mean(-1,keepdims=True)
    L4=L3-E('TEE_FLACH',0.35)*g; t=(L4-med).mean(-1,keepdims=True); L4=L4+np.maximum(-0.42-t,0)*0.8                       # Licht halb geebnet, tiefste Fotoschatten angehoben
    _m=bl(L4.mean(-1),2)-bl(L4.mean(-1),26); L4=L4-(np.sign(_m)*np.minimum(np.abs(_m),0.035)*(1-mb[...,0]))[...,None]   # schwache Flecken (Bildkompression) weg, Falten bleiben
    fa=np.stack([bl(L4[...,c],10) for c in range(3)],-1)-med; L4=L4-0.7*(fa-fa.mean(-1,keepdims=True)); lu=(L4-med).mean(-1,keepdims=True); L4=med+lu+(L4-med-lu)*0.35*(1-np.clip((-lu-0.35)/0.4,0,1))                          # Farbstiche in den Schatten dämpfen
    L4=L4+G*(1-m)*(1-mb)   # Maserung auch in den Schatten, die im kleinen Foto zugelaufen sind
    np.save('ph_'+n+'.npy',L4.astype(np.float32)); print(n,'Mittelton RGB',np.exp(med).round(1)); cv2.imwrite('ph_'+n+'.png',np.clip(np.exp(L4),0,255).astype(np.uint8)[...,::-1])
