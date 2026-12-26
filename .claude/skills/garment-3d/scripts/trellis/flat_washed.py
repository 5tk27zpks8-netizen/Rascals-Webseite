# Washed-Stoff 1:1 aus dem Katalogfoto: Studiolicht herausrechnen, Drucke herausretuschieren -> <seite>_flat.png (RGBA)
import numpy as np, cv2, os
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; SIG=float(os.environ.get('FLAT_SIG','70'))
for side in ('front','back'):
    im=np.array(Image.open(D+side+'_rgba.png')).astype(np.float32); rgb=im[...,:3]; a=(im[...,3]>127).astype(np.float32)
    pm=np.load(D+'printmask_'+side+'.npy')>0.3
    from scipy.ndimage import binary_fill_holes
    pm=binary_fill_holes(cv2.morphologyEx(pm.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))>0)   # dunkle Motivflächen innerhalb der Kontur gehören zum Druck
    pm=pm&(cv2.erode((a>0).astype(np.uint8),np.ones((31,31),np.uint8))>0)   # Kantenreflexe am Umriss sind kein Druck
    pmd=cv2.dilate(pm.astype(np.uint8),np.ones((9,9),np.uint8))
    rgb8=np.clip(rgb,0,255).astype(np.uint8); fill=cv2.inpaint(rgb8,pmd,9,cv2.INPAINT_TELEA).astype(np.float32)
    # echte Washed-Struktur aus einer sauberen Zone darunter einsetzen (Helligkeit lokal angeglichen), weich überblendet
    ys,xs=np.where(pmd>0); h=ys.max()-ys.min()+40; dy=int(h)+10
    src=np.roll(rgb,-dy,axis=0); srcok=np.roll((a>0)&(pmd==0),-dy,axis=0)
    g=lambda X,sg: cv2.GaussianBlur(X,(0,0),sg)
    mloc=lambda X: g(X,25)
    ratio=(mloc(fill)+1)/(mloc(src)+1); tr=src*ratio
    fm=g(cv2.dilate(pmd,np.ones((15,15),np.uint8)).astype(np.float32),6)[...,None]*srcok[...,None]
    fill=fill*(1-fm)+tr*fm
    print(side,'Struktur verschoben um',dy,'px')
    L=fill.mean(-1); w=cv2.erode(a,np.ones((15,15),np.uint8))*(1-pmd)
    light=cv2.GaussianBlur(L*w,(0,0),SIG)/np.maximum(cv2.GaussianBlur(w,(0,0),SIG),1e-3)
    med=np.median(L[w>0.5]); flat=fill*(med/np.maximum(light,1))[...,None]
    al=cv2.erode(im[...,3].astype(np.uint8),np.ones((11,11),np.uint8))   # helle Freistellkante nicht projizieren
    out=np.dstack([np.clip(flat,0,255),al]).astype(np.uint8); Image.fromarray(out,'RGBA').save(D+side+'_flat.png')
    print(side,'Stoff-Median',np.median(fill[w>0.5],0).round(1),'Licht min/max %.0f/%.0f'%(light[w>0.5].min(),light[w>0.5].max()))
