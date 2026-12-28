# Hochaufgelöste Druck-Decals (vorn + hinten) aus der Katalog-Druckmaske.
# Abbildung Welt(x,z) -> Katalogpixel (aus dem Silhouetten-Fit von proj3.py) und RGBA-Texturen.
import numpy as np, cv2, json
from PIL import Image, ImageDraw, ImageFont
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
V=np.load(D+'V.npy'); out={}
FITS={k:tuple(json.load(open(D+'fit_'+k+'.json'))) for k in ('front','back')}
W_INK=np.array([235,234,236])/255.; R_INK=np.array([73,30,47])/255.
FONT='/usr/share/fonts/opentype/inter/Inter-Bold.otf'
def smooth_contours(bm,M):
    cs,hier=cv2.findContours(bm,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    S4=4; acc=np.zeros((bm.shape[0]*S4,bm.shape[1]*S4),np.uint8)
    for i,c in enumerate(cs):  # JPEG-Wellen entfernen, Löcher (A, R) wieder ausstanzen
        q=c[:,0,:].astype(np.float32); n_=len(q); sg_=M*0.7; k_=int(3*sg_)
        if n_>2*k_+2:
            w_=np.exp(-0.5*(np.arange(-k_,k_+1)/sg_)**2); w_/=w_.sum()
            qq=np.vstack([q[-k_:],q,q[:k_]]); q=np.c_[np.convolve(qq[:,0],w_,'valid'),np.convolve(qq[:,1],w_,'valid')]
        cv2.fillPoly(acc,[(q*S4).astype(np.int32)],0 if hier[0][i][3]>=0 else 255)
    return cv2.resize(acc.astype(np.float32)/255.,(bm.shape[1],bm.shape[0]),interpolation=cv2.INTER_AREA)
def typeset(size,text,L0,L1,top,h):  # Sperrsatz zwischen L0..L1, Versalhöhe h
    im=Image.new('L',size,0); d=ImageDraw.Draw(im); F=ImageFont.truetype(FONT,int(h*1.38))
    ws=[d.textlength(c,font=F) for c in text]; gap=((L1-L0)-sum(ws))/(len(text)-1); x=L0; bb=F.getbbox('H')
    for c,w_ in zip(text,ws): d.text((x,top-bb[1]),c,fill=255,font=F); x+=w_+gap
    return np.array(im,np.float32)/255.
SPEC={
 'front':dict(SG=-1,M=8,text=dict(rows=(337,345),cols=(478,587)),rot=False,lines=[]),
 'back':dict(SG=1,M=5,text=dict(rows=(266,576),cols=(583,600)),rot=True,lines=[(565.8,207,770),(591.5,207,243),(591.5,595,765)]),
}
for SIDE,sp in SPEC.items():
    SG=sp['SG']; M=sp['M']
    cat=np.array(Image.open(D+SIDE+'_rgba.png')); cm=cat[...,3]>127
    ys,xs=np.where(cm); cb=(xs.min(),xs.max(),ys.min(),ys.max())
    x=V[:,0]*(-SG); z=V[:,2]; sx,sz,dx,dz=FITS[SIDE]
    bx=(cb[1]-cb[0])/(x.max()-x.min())*sx; bz=(cb[3]-cb[2])/(z.max()-z.min())*sz
    cx=(cb[0]+cb[1])/2+dx; cz=(cb[2]+cb[3])/2+dz; mx=(x.max()+x.min())/2; mz=(z.max()+z.min())/2
    PM=np.load(D+'printmask_'+SIDE+'.npy')
    if SIDE=='back': PM=PM*(np.load(D+'redmask_back.npy')<0.5)
    yy,xx=np.where(PM>0.5)
    if sp['lines']: yy=np.r_[yy,[l[1] for l in sp['lines']],[l[2] for l in sp['lines']]]
    x0,x1,y0,y1=xx.min()-6,xx.max()+7,yy.min()-6,yy.max()+7
    crop=PM[y0:y1,x0:x1].astype(np.float32)
    (r0,r1),(c0,c1)=sp['text']['rows'],sp['text']['cols']
    crop[r0-y0-1:r1-y0+1,c0-x0-1:c1-x0+1]=0  # kleine Zeile wird neu gesetzt
    big=cv2.resize(crop,(crop.shape[1]*M,crop.shape[0]*M),interpolation=cv2.INTER_CUBIC)
    big=cv2.GaussianBlur(big,(0,0),M*0.35)
    a=smooth_contours((big>0.5).astype(np.uint8),M)
    if not sp['rot']:
        t=typeset((a.shape[1],a.shape[0]),'HELLENSTEIN',(c0-x0)*M,(c1-x0)*M,(r0-y0)*M,(r1-r0)*M)
    else:  # senkrecht, Oberlängen nach rechts (wie Katalog): waagerecht setzen, dann 90° im Uhrzeigersinn
        Lr=(r1-r0)*M; hT=(c1-c0)*M
        t0=typeset((Lr,int(hT*1.6)),'HELLENSTEIN',0,Lr,int(hT*0.3),hT)
        t0=np.rot90(t0,-1)  # Anfang oben, Oberkante rechts
        t=np.zeros_like(a); W0=t0.shape[1]; cx_=int((c0-x0)*M+hT/2-W0/2)
        t[(r0-y0)*M:(r0-y0)*M+t0.shape[0],cx_:cx_+W0]=t0[:,:max(0,min(W0,t.shape[1]-cx_))]
    a=np.maximum(a,t)
    red=np.zeros_like(a)
    for lx,ly0,ly1 in sp['lines']:
        im=Image.new('L',(a.shape[1]*4,a.shape[0]*4),0); d=ImageDraw.Draw(im)
        X=(lx-x0)*M*4; hw=3.4/2*M*4
        d.rectangle([X-hw,(ly0-y0)*M*4,X+hw,(ly1-y0)*M*4],fill=255)
        red=np.maximum(red,np.array(im.resize((a.shape[1],a.shape[0]),Image.BOX),np.float32)/255.)
    a=np.maximum(a,red)
    rgb=np.where((red>0.01)[...,None],R_INK,W_INK)/1.2  # Albedo wie im Stoff-Komposit
    rgba=np.dstack([np.broadcast_to(rgb,a.shape+(3,)),a]); Image.fromarray((rgba*255).round().astype(np.uint8),'RGBA').save(D+'decal_'+SIDE+'.png')
    out[SIDE]=dict(SG=SG,cx=float(cx),cz=float(cz),mx=float(mx),mz=float(mz),bx=float(bx),bz=float(bz),x0=int(x0),x1=int(x1),y0=int(y0),y1=int(y1))
    print(SIDE,rgba.shape,'bx %.0f bz %.0f'%(bx,bz))
json.dump(out,open(D+'decal.json','w'))
