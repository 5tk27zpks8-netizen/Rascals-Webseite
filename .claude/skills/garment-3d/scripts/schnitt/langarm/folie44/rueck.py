# Rückseite: im Katalog nicht gezeigt. Vorderfoto ohne Druck gespiegelt, eigener sehr ruhiger Faltenwurf: Rumpffalten von Folie 46, Ärmelfalten von Folie 9 über die Netzlage übertragen
import cv2,numpy as np
from scipy.interpolate import griddata
bl=lambda A,s: cv2.GaussianBlur(A.astype(np.float32),(0,0),s)
I=cv2.imread('front.png').astype(np.float32); al=cv2.imread('front_rgba.png',cv2.IMREAD_UNCHANGED)[...,3]; H,W=al.shape; P=np.load('printmask_front.npy'); a=al>250; L=np.log(np.maximum(I,6))
def fuell(L,w,qs):
    R=None
    for q in qs: s=bl(w,q); v=np.stack([bl(L[...,c]*w,q) for c in range(3)],-1)/np.maximum(s,1e-4)[...,None]; k=np.clip((s-.03)/.3,0,1)[...,None]; R=v if R is None else R*(1-k)+v*k
    return R
g=cv2.erode(a.astype(np.uint8),np.ones((5,5)))>0; pm=cv2.dilate((P>.05).astype(np.uint8),np.ones((11,11)))>0; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
A=lambda *q: np.array(q,float); F,B={},{}; exec(open('masse.py').read())   # Kapuze und Bauchtasche gibt es hinten so nicht: herausrechnen
KM=H; H,W=al.shape
hals=np.zeros((H,W),np.uint8)
for P_ in (np.vstack([[[330,0],[330,128]],KM['Bl'],KM['Br'][::-1],[[770,135],[770,0]]]),KM['T']): cv2.fillPoly(hals,[np.round(P_).astype(np.int32)],1)
hals=cv2.dilate(hals,np.ones((21,21)))>0
frei=(g&~pm&~hals).astype(np.float32); F_=fuell(L,frei,(120,60,30,14,7)); m=np.clip(bl((pm|hals|~g).astype(np.float32),2)*1.4,0,1)[...,None]; L=L*(1-m)+F_*m
tief=fuell(L,g.astype(np.float32),(80,44)); L=L[:,::-1]; tief=tief[:,::-1]; f=np.load('form.npz'); fal=np.zeros((H,W),np.float32); wg=fal.copy()
for d,t,k in (('sh46','rumpf_h',.42),('sh9','arm_hL',.45),('sh9','arm_hR',.45)):
    q=np.load('../%s/ph_back.npy'%d).mean(-1); G=np.load('../%s/form.npz'%d); mk=cv2.imread('../%s/back_rgba.png'%d,cv2.IMREAD_UNCHANGED)[...,3]>250; mk=cv2.erode(mk.astype(np.uint8),np.ones((9,9))).astype(np.float32); n=lambda s: bl(q*mk,s)/np.maximum(bl(mk,s),1e-3); b=(n(5)-n(36))*np.clip(bl(mk,5)*2-1,0,1)
    p,r=f[t+'_Ph'],G[t+'_Ph']; i=lambda A: A[np.linspace(0,A.shape[0]-1,90).astype(int)][:,np.linspace(0,A.shape[1]-1,60).astype(int)].reshape(-1,2); z=np.stack([griddata(i(p),i(r)[:,c],(xx,yy)) for c in (0,1)],-1); o=np.isfinite(z[...,0]); v=cv2.remap(b,np.nan_to_num(z[...,0]).astype(np.float32),np.nan_to_num(z[...,1]).astype(np.float32),cv2.INTER_LINEAR); e=cv2.distanceTransform(o.astype(np.uint8),2,5); fal+=np.where(o,np.clip(v,-.28,.22)*k*np.clip(e/14,0,1),0)
fal*=np.clip((yy-150)/60,0,1)*np.clip((828-yy)/16,0,1)   # Schulter und Bund bleiben ruhig
gl=np.clip((np.abs(xx-(1088-544))-330)/20,0,1)*0; ru=tief*.75+np.median(tief[a[:,::-1]],0)*.25; L=ru+(L-tief)*.45+fal[...,None]
al2=al[:,::-1].copy(); cv2.imwrite('back_rgba.png',np.dstack([np.exp(L).clip(0,255),al2]).astype(np.uint8)); A_=al2[...,None]/255.; cv2.imwrite('back.png',(np.exp(L)*A_+255*(1-A_)).clip(0,255).astype(np.uint8))
o=np.hstack([cv2.imread('front.png'),cv2.imread('back.png')]); cv2.imwrite('b2.png',(255*(o/255.)**.5).astype(np.uint8))
