# Katalog-Druck -> hochaufgelöstes RGBA-Decal: Farbklassen (k-means), je Klasse geglättete Konturen, Komposit.
import numpy as np, cv2
def smooth_fill(bm,M,sig=0.7,S4=4):
    cs,hier=cv2.findContours(bm.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    acc=np.zeros((bm.shape[0]*S4,bm.shape[1]*S4),np.uint8)
    if hier is None: return np.zeros(bm.shape,np.float32)
    order=sorted(range(len(cs)),key=lambda i: hier[0][i][3]>=0)  # erst Außenkonturen, dann Löcher
    for i in order:
        q=cs[i][:,0,:].astype(np.float32); sg_=M*sig; k_=int(3*sg_)
        if len(q)>2*k_+2 and k_>0:
            w_=np.exp(-0.5*(np.arange(-k_,k_+1)/sg_)**2); w_/=w_.sum()
            qq=np.vstack([q[-k_:],q,q[:k_]]); q=np.c_[np.convolve(qq[:,0],w_,'valid'),np.convolve(qq[:,1],w_,'valid')]
        cv2.fillPoly(acc,[((q+0.5)*S4-0.5).astype(np.int32)],0 if hier[0][i][3]>=0 else 255)
    return cv2.resize(acc.astype(np.float32)/255.,(bm.shape[1],bm.shape[0]),interpolation=cv2.INTER_AREA)
def vectorize(rgb,mask,K,M,colors=None,sig=0.7,seed=1):
    """rgb: HxWx3 (0..1), mask: HxW (0..1) Druckbereich. Gibt RGBA (H*M x W*M) und Klassenfarben zurück."""
    H,W=mask.shape; sel=mask>0.5
    lab=cv2.cvtColor((rgb*255).astype(np.uint8),cv2.COLOR_RGB2LAB).astype(np.float32)
    if colors is None:
        crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,50,0.2); cv2.setRNGSeed(seed)
        _,lbl,cen=cv2.kmeans(lab[sel],K,None,crit,8,cv2.KMEANS_PP_CENTERS)
        cen_lab=cen
    else:
        cen_lab=cv2.cvtColor((np.array(colors,np.float32)[None]*255).astype(np.uint8),cv2.COLOR_RGB2LAB)[0].astype(np.float32)
    d=np.linalg.norm(lab[...,None,:]-cen_lab[None,None],axis=-1); L=np.argmin(d,-1)
    # Klassenfarbe: robuster Median der sauber zugeordneten Pixel (nicht Mischpixel an Kanten)
    cols=[]
    for k in range(len(cen_lab)):
        mk=sel&(L==k); er=cv2.erode(mk.astype(np.uint8),np.ones((3,3),np.uint8))>0
        src=rgb[er] if er.sum()>20 else rgb[mk]
        cols.append(np.median(src,0) if len(src) else np.zeros(3))
    cols=np.array(cols) if colors is None else np.array(colors)
    big_sel=cv2.resize(mask.astype(np.float32),(W*M,H*M),interpolation=cv2.INTER_CUBIC)
    big_sel=cv2.GaussianBlur(big_sel,(0,0),M*0.35)
    alpha=smooth_fill(big_sel>0.5,M,sig)
    area=[(L[sel]==k).sum() for k in range(len(cols))]
    Lb=cv2.resize(L.astype(np.uint8),(W*M,H*M),interpolation=cv2.INTER_NEAREST)
    out=cv2.GaussianBlur(cols[Lb].astype(np.float32),(0,0),M*0.5)  # Grundfarbe: nächste Klasse (keine schwarzen Lücken)
    for k in np.argsort(area)[::-1]:  # große Flächen zuerst, Details obendrauf
        mk=((L==k)&sel).astype(np.float32)
        b=cv2.GaussianBlur(cv2.resize(mk,(W*M,H*M),interpolation=cv2.INTER_CUBIC),(0,0),M*0.35)
        a_=smooth_fill(b>0.5,M,sig)
        out=out*(1-a_[...,None])+cols[k][None,None]*a_[...,None]
    # Lücken (unklassifiziert) mit nächster Klassenfarbe füllen
    return np.dstack([out,alpha]),cols,L
