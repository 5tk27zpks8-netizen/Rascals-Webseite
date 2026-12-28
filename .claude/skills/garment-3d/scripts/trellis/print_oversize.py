# Oversize washed: Drucke als Decals. Schriftzüge aus dem Katalogfoto (Konturen auf gerade Kanten gezogen, Farbe gemessen,
# Washed-Körnung aus dem Foto), Helmlogo aus dem freigestellten Katalogmotiv (Folie 64) in die gemessene Box.
import numpy as np, cv2, os, sys
from PIL import Image
from scipy import ndimage
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
MOTIV=sys.argv[1]
def letters(rgb,mask,box,M,eps=0.5):
    x0,x1,y0,y1=box; crop=mask[y0:y1,x0:x1].astype(np.float32)
    big=cv2.GaussianBlur(cv2.resize(crop,((x1-x0)*M,(y1-y0)*M),interpolation=cv2.INTER_CUBIC),(0,0),M*0.5)
    cs,hi=cv2.findContours((big>0.5).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    SS=2; canv=np.zeros((big.shape[0]*SS,big.shape[1]*SS),np.uint8)
    ap=[(cv2.approxPolyDP(c,eps*M,True)*SS).astype(np.int32) for c in cs]
    for i in range(len(ap)): cv2.drawContours(canv,ap,i,255 if hi[0][i][3]<0 else 0,-1,cv2.LINE_8,hi,0)
    fill=cv2.resize(canv.astype(np.float32)/255.,(big.shape[1],big.shape[0]),interpolation=cv2.INTER_AREA)
    fill=np.clip((cv2.GaussianBlur(fill,(0,0),M*0.3)-0.5)*2.2+0.5,0,1)
    col=np.median(rgb[mask],0); col=np.full(3,col.mean())   # neutral bei gemessener Helligkeit
    L=rgb.mean(-1); grain=cv2.resize((L[y0:y1,x0:x1]/max(col.mean(),1e-3)).astype(np.float32),(big.shape[1],big.shape[0]),interpolation=cv2.INTER_CUBIC)
    grain=np.clip(grain,0.85,1.08)**0.6   # Washed-Körnung des Drucks
    return fill,col,grain
def front_from_back(D,M):
    """Kleiner Brustschriftzug (Buchstaben im Foto nur ~32 px hoch): Buchstabenformen aus dem großen Rückendruck
    (gleiche College-Schrift), aufgerichtet und in die im Foto gemessene Box jedes Buchstabens eingepasst."""
    rb=np.array(Image.open(D+'back.png').convert('RGB')).astype(np.float32); pb=np.load(D+'printmask_back.npy')>0.5
    lab,n=ndimage.label(pb); L=[]
    for i in range(1,n+1):
        ys,xs=np.where(lab==i)
        if len(ys)>2000 and ys.max()<340 and ys.min()>165: L.append((xs.min(),i))
    L=[i for _,i in sorted(L)]
    rf=np.array(Image.open(D+'front.png').convert('RGB')).astype(np.float32); sub=rf[255:335,590:760].mean(-1)
    fl,fn=ndimage.label(sub>135); boxes=sorted([(o[1].start+590,o[1].stop+590,o[0].start+255,o[0].stop+255) for o in ndimage.find_objects(fl) if (o[0].stop-o[0].start)>15])
    assert len(boxes)==len(L)==7,(len(boxes),len(L))
    fx0=min(b[0] for b in boxes)-6; fx1=max(b[1] for b in boxes)+6; fy0=min(b[2] for b in boxes)-6; fy1=max(b[3] for b in boxes)+6
    # Wort statt Einzelboxen: gemeinsame Höhe (Median), Grundlinie = Ausgleichsgerade der Box-Unterkanten,
    # Buchstabenbreiten aus den Boxen, Abstände gleichmäßig über die gemessene Wortbreite verteilt
    hts=np.array([b[3]-b[2] for b in boxes]); Hc=float(np.median(hts))
    cxs=np.array([(b[0]+b[1])/2 for b in boxes]); bots=np.array([b[3] for b in boxes]); kfit=np.polyfit(cxs,bots,1)
    wds=np.array([b[1]-b[0] for b in boxes],float); gap=((boxes[-1][1]-boxes[0][0])-wds.sum())/(len(boxes)-1)
    xs_=[boxes[0][0]]
    for w_ in wds[:-1]: xs_.append(xs_[-1]+w_+gap)
    boxes=[(int(round(x)),int(round(x+w_)),int(round(np.polyval(kfit,x+w_/2)-Hc)),int(round(np.polyval(kfit,x+w_/2)))) for x,w_ in zip(xs_,wds)]
    fy0=min(b[2] for b in boxes)-6; fy1=max(b[3] for b in boxes)+6
    ang_base=0.0   # Neigung steckt jetzt in den Boxpositionen; Buchstaben stehen aufrecht wie im Foto
    canvas=np.zeros(((fy1-fy0)*M,(fx1-fx0)*M),np.float32)
    ang_base=np.degrees(np.arctan2((boxes[-1][2]+boxes[-1][3])/2-(boxes[0][2]+boxes[0][3])/2,(boxes[-1][0]+boxes[-1][1])/2-(boxes[0][0]+boxes[0][1])/2))
    cen=[]
    for li in L:
        yy_,xx_=np.where(lab==li); cen.append(((xx_.min()+xx_.max())/2,(yy_.min()+yy_.max())/2))
    cen=np.array(cen); arcfit=np.polyfit(cen[:,0],cen[:,1],2)
    for li,(bx0,bx1,by0,by1) in zip(L,boxes):
        m=(lab==li).astype(np.uint8); ys,xs=np.where(m); c=max(xs.max()-xs.min(),ys.max()-ys.min())
        cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2
        # Neigung des Buchstabens im Bogen: Lage der Mittelachse über die Momente
        ang=0.0   # College-Bogenschrift: Buchstaben stehen senkrecht, nicht radial
        U=8; big=cv2.resize(m.astype(np.float32),(1024*U//2,1024*U//2),interpolation=cv2.INTER_CUBIC)   # 4-fach
        R=cv2.getRotationMatrix2D((cx*U/2,cy*U/2),ang,1.0); up=cv2.warpAffine(big,R,(big.shape[1],big.shape[0]),flags=cv2.INTER_LINEAR)
        yy,xx=np.where(up>0.5); up=up[yy.min():yy.max()+1,xx.min():xx.max()+1]
        tw,th=(bx1-bx0)*M,(by1-by0)*M; let=cv2.resize(up,(tw,th),interpolation=cv2.INTER_AREA)
        R2=cv2.getRotationMatrix2D((tw/2,th/2),-ang_base,1.0); let=cv2.warpAffine(let,R2,(tw,th))
        ox,oy=(bx0-fx0)*M,(by0-fy0)*M; canvas[oy:oy+th,ox:ox+tw]=np.maximum(canvas[oy:oy+th,ox:ox+tw],let)
    fill=np.clip((cv2.GaussianBlur(canvas,(0,0),M*0.25)-0.5)*2.4+0.5,0,1)
    col=np.full(3,np.median(rf[np.load(D+'printmask_front.npy')>0.5],0).mean())
    print('vorn: 7 Buchstaben aus dem Rückendruck, Grundlinie %.1f°'%ang_base)
    return fill,col,(fx0,fx1,fy0,fy1)
out={}
for side in ('front','back'):
    rgb=np.array(Image.open(D+side+'.png').convert('RGB')).astype(np.float32)
    pm=np.load(D+'printmask_'+side+'.npy')>0.5; lab,n=ndimage.label(pm)
    let=np.zeros_like(pm); helm=np.zeros_like(pm)
    for i in range(1,n+1):
        ys,xs=np.where(lab==i)
        if len(ys)<150: continue
        if side=='back' and ys.min()>=300: helm|=lab==i
        elif xs.max()-xs.min()>12 and ys.min()>165: let|=lab==i
    M=10 if side=='front' else 6
    allm=let|helm; ys,xs=np.where(allm); x0,x1,y0,y1=xs.min()-6,xs.max()+7,ys.min()-6,ys.max()+7
    if side=='front':
        fill,col,(x0,x1,y0,y1)=front_from_back(D,M); grain=np.ones_like(fill)
    else:
        fill,col,grain=letters(rgb,let,(x0,x1,y0,y1),M)
    rgba=np.zeros(fill.shape+(4,),np.float32); rgba[...,:3]=col/255.*grain[...,None]; rgba[...,3]=fill
    if helm.any():
        hy,hx=np.where(helm); bx0,bx1,by0,by1=hx.min(),hx.max()+1,hy.min(),hy.max()+1
        logo=Image.open(MOTIV).convert('RGBA'); la=np.array(logo); ly,lx=np.where(la[...,3]>20); logo=logo.crop((lx.min(),ly.min(),lx.max()+1,ly.max()+1))
        la=np.array(logo).astype(np.float32); A_=la[...,3]>127; Lw=la[...,:3].mean(-1); sat=la[...,:3].max(-1)-la[...,:3].min(-1)
        white=A_&(Lw>200)&(sat<40)
        inner=A_&~white; dout=cv2.distanceTransform(A_.astype(np.uint8),cv2.DIST_L2,5)
        rim=np.median(dout[inner&(cv2.dilate(white.astype(np.uint8),np.ones((3,3),np.uint8))>0)])   # Randdicke (px)
        keep=float(os.environ.get('OV_RIM_KEEP','0.21'))   # Katalog: Rand ca. 1,8 % der Logobreite
        dist_inner=cv2.distanceTransform((~inner).astype(np.uint8),cv2.DIST_L2,5)
        newA=inner|(white&(dist_inner<=rim*keep))
        al_=cv2.GaussianBlur(newA.astype(np.float32),(0,0),0.8)
        red=inner&(la[...,0]>la[...,2]+60)&(la[...,0]>110)
        if red.any(): la[red,:3]=np.median(la[red,:3],0)
        la[...,3]=np.clip(al_*255,0,255); logo=Image.fromarray(la.astype(np.uint8),'RGBA')
        ly,lx=np.where(la[...,3]>20); logo=logo.crop((lx.min(),ly.min(),lx.max()+1,ly.max()+1))
        print('Logo: Rand %.1f px -> %.1f px, Rot flach %d px'%(rim,rim*keep,int(red.sum())))
        W_,H_=(bx1-bx0)*M,(by1-by0)*M; L_=np.array(logo.resize((W_,H_),Image.LANCZOS)).astype(np.float32)/255.
        ox,oy=(bx0-x0)*M,(by0-y0)*M; sub=rgba[oy:oy+H_,ox:ox+W_]; al=L_[...,3:4]
        sub[...,:3]=L_[...,:3]*al+sub[...,:3]*(1-al); sub[...,3:4]=np.maximum(sub[...,3:4],al)
        print(side,'Helm-Box',bx0,bx1,by0,by1,'Seitenverh. Motiv %.2f Box %.2f'%(logo.size[0]/logo.size[1],(bx1-bx0)/(by1-by0)))
    lab_,n_=ndimage.label(rgba[...,3]>0.1); sz_=ndimage.sum(np.ones_like(lab_),lab_,range(1,n_+1))
    small_=np.isin(lab_,1+np.where(sz_<float(os.environ.get('OV_SPECK_PX','400')))[0]); rgba[small_,3]=0; print(side,'Splitter entfernt',int((sz_<float(os.environ.get('OV_SPECK_PX','400'))).sum()))
    rgba[...,:3]=np.clip(rgba[...,:3]*float(os.environ.get('OV_DECAL_GAIN','1.11')),0,1)   # Druckhelligkeit gegen Katalog kalibriert
    Image.fromarray((np.clip(rgba,0,1)*255).round().astype(np.uint8),'RGBA').save(D+'decal_'+side+'.png')
    np.save(D+'printbox_'+side+'.npy',np.array([x0,x1,y0,y1])); print(side,'Schrift',col.round(),'Decal',rgba.shape,'Box',x0,x1,y0,y1)
