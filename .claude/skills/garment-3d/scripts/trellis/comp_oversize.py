# Oversize washed (Folie 16): Washed-Stoff 1:1 aus dem Katalog projiziert (Licht herausgerechnet, flat.py),
# unsichtbare Zonen aus der TRELLIS-Textur in gleicher Statistik, feine Jersey-Struktur. Drucke als Decals.
import numpy as np, cv2, os
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; N=2048
cov=np.load(D+'cov.npy'); tex=np.load(D+'tex.npy')[...,:3]
pf=np.load(D+'proj_front.npy')[...,:3]; pb=np.load(D+'proj_back.npy')[...,:3]
wf=np.load(D+'wm_front.npy'); wb=np.load(D+'wm_back.npy')
nrm=np.load(D+'nrm.npy'); pos=np.load(D+'pos.npy')
ss=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
# Foto nur auf Flächen, die zur jeweiligen Kamera zeigen (Flanken sonst verzerrt/fleckig)
nb_=cv2.GaussianBlur(nrm[...,1].astype(np.float32),(0,0),5)   # geglättete Normale -> weiche, nicht ausgefranste Übergänge
wf=wf*ss(0.12,0.42,-nb_); wb=wb*ss(0.12,0.42,nb_)
wf=cv2.GaussianBlur(wf.astype(np.float32),(0,0),4); wb=cv2.GaussianBlur(wb.astype(np.float32),(0,0),4); ws=wf+wb
pr=(pf*wf[...,None]+pb*wb[...,None])/np.maximum(ws,1e-6)[...,None]; wc=np.clip(ws,0,1)
_l=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); _s=lambda c: np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
K=float(os.environ.get('OV_K','0.225'))   # Kalibrierung Render gegen Katalog (Helligkeit)
KF=float(os.environ.get('OV_KF','1.0'))   # Vorderfoto heller ausgeleuchtet als Rückenfoto
kk=K*(KF*wf+wb)/np.maximum(ws,1e-6)
STOPS=float(os.environ.get('OV_STOPS','2.5')); GAM=float(os.environ.get('OV_GAMMA','1.75'))   # Belichtung im Render um STOPS gesenkt, Albedo entsprechend heller
lin=_l(pr/1.2/0.735); mlin=np.median(lin[(ws>0.5)&cov],0)
# Bänder trennen: feine Washed-Körnung (< ca. 1 cm) verstärken, grobe Foto-Schattierung (Falten im Katalogfoto) dämpfen
lin=np.maximum(lin,1e-5); L0=cv2.GaussianBlur(lin.astype(np.float32),(0,0),float(os.environ.get('OV_BAND','5')))+1e-5
lin=mlin*np.minimum(lin/L0,float(os.environ.get('OV_RCLIP','1.8')))**GAM*(L0/mlin)**float(os.environ.get('OV_LOWK','0.55'))   # helle Nahtpunkte nicht überhöhen
alb=_s(np.clip(lin*(kk*2**STOPS)[...,None],0,1))
ok=cov&(wc>0.8)
# Ersatz für Zonen ohne Katalogsicht: TRELLIS-Textur auf Mittelwert/Streuung des projizierten Stoffs gebracht
# Ersatz für Flanken/Innenseiten: echte Washed-Struktur aus dem Bauch des Rückenfotos, gespiegelt gekachelt,
# triplanar über die 3D-Position im Katalogmaßstab (px/m aus der Silhouettenanpassung)
import json
dj=json.load(open(D+'decal.json')); PPM=0.5*(dj['back']['bx']+dj['back']['bz'])
src=np.array(Image.open(D+'back_flat.png')).astype(np.float32)[...,:3]/255.
y0,y1,x0,x1=[int(v) for v in os.environ.get('OV_TILE','600,860,330,650').split(',')]
tile=src[y0:y1,x0:x1]; tile=np.concatenate([tile,tile[::-1]],0); tile=np.concatenate([tile,tile[:,::-1]],1)
tile=tile/np.median(tile.reshape(-1,3),0)                      # nur Struktur, Farbe kommt vom Bauch
_hp=float(os.environ.get('OV_TILE_HP','5'))                    # Hochpass: Faltenschatten des Fotos raus, nur Washed-Körnung bleibt (sonst Paisley-Muster beim Kacheln)
if _hp>0: tile=tile/np.maximum(cv2.GaussianBlur(tile,(0,0),_hp,borderType=cv2.BORDER_REFLECT),1e-3)
tile=np.maximum(tile,1e-3)**float(os.environ.get('OV_TGAM','1.4'))*1.0; tile/=np.median(tile.reshape(-1,3),0)
th,tw=tile.shape[:2]
def samp(a,b):
    ia=np.mod((a*PPM).astype(int),tw); ib=np.mod((b*PPM).astype(int),th); return tile[ib,ia]
an=np.abs(nrm)+1e-6; an=an**4; an/=an.sum(-1,keepdims=True)
T3=samp(pos[...,1],-pos[...,2])*an[...,0:1]+samp(pos[...,0],-pos[...,2])*an[...,1:2]+samp(pos[...,0],pos[...,1])*an[...,2:3]
mu_p=np.median(alb[ok],0)
fb=np.clip(T3*mu_p,0,1)
w2=np.clip(wc,0,1).astype(np.float32)[...,None]
base=alb*w2+fb*(1-w2)
if os.environ.get('OV_DBG')=='1': base=base*0+np.dstack([1-w2[...,0],w2[...,0]*0.3,w2[...,0]*0.3])*0.15   # rot = Ersatz, grau = Foto
V=np.load(D+'V.npy'); zb={}
for sg in (-1,1):
    m=(V[:,1]*sg>0)&(np.abs(V[:,0])<0.40); xb=np.round(V[m,0]/0.01).astype(int); zz=V[m,2]
    d={}
    for xi,z in zip(xb,zz): d[xi]=min(d.get(xi,9),z)
    zb[sg]=d
# Saumkante pro Seite als glatte Kurve über x (statt 1-cm-Stufen), nur der Rumpf (Ärmel ausgenommen)
from scipy.ndimage import gaussian_filter1d
sgm=np.where(pos[...,1]>0,1,-1); zbot=np.full(pos.shape[:2],9.0); BODY={}
for sg in (-1,1):
    ks=np.array(sorted(zb[sg])); zs=np.array([zb[sg][k] for k in ks]); z0=zs.min()
    body=zs<z0+0.06; kb=ks[body]; BODY[sg]=(kb.min()*0.01+0.012,kb.max()*0.01-0.012)
    zs_s=gaussian_filter1d(np.where(body,zs,z0),1.2)
    m=sgm==sg; zbot[m]=np.interp(pos[...,0][m],ks*0.01,zs_s)
inbody=np.zeros(pos.shape[:2],bool)
for sg in (-1,1): inbody|=(sgm==sg)&(pos[...,0]>BODY[sg][0])&(pos[...,0]<BODY[sg][1])
print('Rumpfbreite Saum',{k:(round(a,3),round(b,3)) for k,(a,b) in BODY.items()})
dh=(pos[...,2]-zbot)*1000                                   # mm über der Saumkante
HM=float(os.environ.get('OV_HEM_MM','36'))
ph=np.mod(np.abs(pos[...,0])*1000,2.6); dash=np.clip(np.minimum(ph,1.9-ph)/0.5,0,1)*(ph<1.9)
hem=np.exp(-((dh-HM)/0.9)**2)*dash*(cov)*inbody     # Steppreihe ca. 2 mm breit (Texel ~1 mm)
fold=np.clip((HM-dh)/HM,0,1)**0.5*(dh<HM)*inbody*(dh>-5) # umgeschlagener Saumstreifen unter der Naht
base_hem=(hem,fold)
# Saumstreifen wie im Katalog: unter der Steppreihe heller, längs gestreifter Umschlag (Foto-Naht an der Kante wird ersetzt)
band=np.clip((HM+1.5-dh)/3.0,0,1)*(dh>-15)*inbody*cov
_r=np.random.default_rng(7); sn=_r.standard_normal((N,N)).astype(np.float32); sn=cv2.GaussianBlur(sn,(0,0),sigmaX=2.5,sigmaY=14); sn/=sn.std()
bandtex=fb*float(os.environ.get('OV_BAND_GAIN','1.42'))*(1+0.16*sn)[...,None]
base=base*(1-band[...,None])+bandtex*band[...,None]
# Ärmelsaum: flacher Umschlag (ca. 2,4 cm) mit Steppreihe und hellerem Waschungsrand wie am unteren Saum
SH=float(os.environ.get('OV_SLEEVE_HEM_MM','24'))
if SH>0:
    ax=np.abs(pos[...,0]); sl=cov&(ax>0.29)&(pos[...,2]>float(os.environ.get('OV_SLEEVE_ZMIN','0.02')))
    Vs=V[np.abs(V[:,0])>0.33]; best=None
    for th in np.radians(np.arange(0,61,3)):
        sv=np.abs(Vs[:,0])*np.cos(th)-Vs[:,2]*np.sin(th); top=sv[sv>np.percentile(sv,97)]
        sc_=top.std()
        if best is None or sc_<best[0]: best=(sc_,th,np.percentile(sv,99.7))
    _,th,smax=best
    # Saumkante je Winkelsektor um die Ärmelachse (Öffnung ist nicht eben)
    c_,s_=np.cos(th),np.sin(th)
    def _sp(axv,zv,yv): return axv*c_-zv*s_, axv*s_+zv*c_, yv
    Vs2=V[np.abs(V[:,0])>0.30]; sv,pv,yv=_sp(np.abs(Vs2[:,0]),Vs2[:,2],Vs2[:,1])
    pc,yc_=np.median(pv[sv>np.percentile(sv,90)]),np.median(yv[sv>np.percentile(sv,90)])
    NSEC=36; sec=((np.arctan2(yv-yc_,pv-pc)+np.pi)/(2*np.pi)*NSEC).astype(int)%NSEC
    smx=np.array([np.percentile(sv[sec==k],99.5) if (sec==k).sum()>5 else smax for k in range(NSEC)])
    smx=np.convolve(np.r_[smx[-2:],smx,smx[:2]],np.ones(5)/5,'valid')
    st_,pt_,yt_=_sp(ax,pos[...,2],pos[...,1]); kt=((np.arctan2(yt_-yc_,pt_-pc)+np.pi)/(2*np.pi)*NSEC).astype(int)%NSEC
    dS=(smx[kt]-st_)*1000; sl&=(dS>-15)&(dS<80); dS=np.where(sl,dS,999)
    sband=np.clip((SH+1.5-dS)/3.0,0,1)*(dS>-15)*sl
    base=base*(1-sband[...,None])+bandtex*sband[...,None]
    shem=np.exp(-((dS-SH)/0.9)**2)*sl
    ph2=np.mod((pos[...,1]+pos[...,2])*1000,2.6); dash2=np.clip(np.minimum(ph2,1.9-ph2)/0.5,0,1)*(ph2<1.9)
    base_hem=(np.maximum(base_hem[0],shem*dash2),np.maximum(base_hem[1],np.clip((SH-dS)/SH,0,1)**0.5*(dS<SH)*sl))
    SHEM=np.exp(-((dS-SH)/2.2)**2)*sl
    print('Ärmelsaum Winkel',round(float(np.degrees(th)),1),'Texel',int((sband>0.5).sum()))
else: SHEM=0
# Rückenkragen: Rippbündchen ca. 2 cm unter der Halskante mit Steppreihe (Katalog Rückansicht)
NB_MM=float(os.environ.get('OV_NECKRIB_MM','20'))
if NB_MM>0:
    Xp,Yp,Zp=pos[...,0],pos[...,1],pos[...,2]
    Vn=V[(np.abs(V[:,0])<0.17)&(V[:,1]>0)]; xb_=np.round(Vn[:,0]/0.01).astype(int); zr={}
    for xi,z in zip(xb_,Vn[:,2]): zr[xi]=max(zr.get(xi,-9),z)
    ks_=np.array(sorted(zr)); zs_=gaussian_filter1d(np.array([zr[k] for k in ks_]),1.0)
    ztop=np.interp(Xp,ks_*0.01,zs_); dn=(ztop-Zp)*1000
    nk=cov&(Yp>0.0)&(np.abs(Xp)<0.16)&(nrm[...,1]>0.2)&(dn>-2)&(dn<NB_MM+6)
    rib_=0.5+0.5*np.sin(2*np.pi*Xp*1000/3.0)
    rb_=np.clip((NB_MM-dn)/2.0,0,1)*nk
    base=base*(1+float(os.environ.get('OV_NECKRIB_AMP','0.5'))*(rib_-0.5)*rb_-0.10*rb_)[...,None]
    nst=np.exp(-((dn-NB_MM-1.5)/0.9)**2)*nk
    ph3=np.mod(np.abs(Xp)*1000,2.6); dash3=np.clip(np.minimum(ph3,1.9-ph3)/0.5,0,1)*(ph3<1.9)
    base_hem=(np.maximum(base_hem[0],nst*dash3),base_hem[1])
    SHEM=np.maximum(SHEM,np.exp(-((dn-NB_MM-1.5)/2.2)**2)*nk)
    print('Rückenkragen-Rippe Texel',int((rb_>0.5).sum()))
ao=np.array(Image.open(D+'ao.png').convert('L').resize((N,N),Image.BICUBIC)).astype(np.float32)/255.
# Flicken-Felder: gleiche Washed-Struktur wie die Umgebung, keine AO-Abdunklung (Flicken liegt 0,6 mm über dem Loch)
if os.path.exists(D+'patch_fields.json'):
    pf=json.load(open(D+'patch_fields.json')); fm=np.zeros((N,N),np.float32); sc_=N/pf['RU']
    for xx_,yy_,hf in pf['fields']: fm[int((yy_-hf-3)*sc_):int((yy_+hf+3)*sc_),int((xx_-hf-3)*sc_):int((xx_+hf+3)*sc_)]=1
    ao=np.where(fm>0,1.0,ao); base=base*(1-fm[...,None])+fb*fm[...,None]
if os.path.exists(D+'patch_fields.json') and fm.any():
    # Flicken-Texel: Farbe der im Raum nächsten echten Stofftexel übernehmen (keine sichtbare Kante)
    from scipy.spatial import cKDTree
    P3=np.load(D+'pos.npy'); src=cov&(fm==0); dst=cov&(fm>0)
    ys_,xs_=np.where(src); sel=np.arange(len(ys_))[::3]
    tr=cKDTree(P3[ys_[sel],xs_[sel]]); yd,xd=np.where(dst)
    dd,ii=tr.query(P3[yd,xd],k=6)
    w_=1/(dd+1e-4); w_/=w_.sum(1,keepdims=True)
    base[yd,xd]=(base[ys_[sel][ii],xs_[sel][ii]]*w_[...,None]).sum(1)
    ao[yd,xd]=(ao[ys_[sel][ii],xs_[sel][ii]]*w_).sum(1)
    print('Flicken-Texel aus Nachbarschaft',len(yd))
base=base*(0.90+0.10*cv2.GaussianBlur(ao,(0,0),3.0))[...,None]
base=base*(1+float(os.environ.get('OV_HEM_GAIN','0.55'))*base_hem[0][...,None]+float(os.environ.get('OV_EDGE_LIGHT','0.08'))*base_hem[1][...,None])
rng=np.random.default_rng(3)
def oct_(sig):
    n=rng.standard_normal((N,N)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),sig); return n/n.std()
gf=0.6*oct_(0.9)+0.4*oct_(2.0); gf/=gf.std()
edge=np.maximum(np.exp(-((dh-HM)/2.2)**2)*inbody,SHEM)          # Wulst an der Steppkante
h=0.5+0.10*gf-0.30*base_hem[0]+0.25*edge
def pad(A,M,n=16):
    A=A.astype(np.float32).copy(); m=M.astype(np.float32)
    for _ in range(n):
        s2=cv2.blur(A*(m[...,None] if A.ndim==3 else m),(3,3)); w2_=cv2.blur(m,(3,3))
        f=(m==0)&(w2_>0); A[f]=(s2/np.maximum(w2_,1e-6)[...,None] if A.ndim==3 else s2/np.maximum(w2_,1e-6))[f]; m=np.maximum(m,(w2_>0).astype(np.float32))
    return A
h=0.5+(h-0.5)*(1-float(os.environ.get('OV_FLANK_FLAT','0.75'))*ss(0.45,0.85,np.abs(nrm[...,0])))*(1-float(os.environ.get('OV_BACK_FLAT','0.5'))*ss(0.2,0.6,nrm[...,1]))   # Flanken/Ärmelseiten: weniger Knitterrelief
base=pad(np.clip(base,0,1),cov); h=pad(h,cov)
# Schwarze Fehltexel (Projektionslücken/Fotoschatten) aus der Umgebung auffüllen
lum=base.mean(2); med=float(np.median(lum[cov]))
blk=cov&(lum<float(os.environ.get('OV_BLACK_FRAC','0.40'))*med)
blk=cv2.dilate(blk.astype(np.uint8),np.ones((5,5),np.uint8))>0
b8=(np.clip(base,0,1)*255).round().astype(np.uint8)
lum8=b8.mean(2).astype(np.float32); op=cv2.morphologyEx(lum8,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
med8=cv2.medianBlur(lum8.astype(np.uint8),9).astype(np.float32)+1
keep=(base_hem[0]>0.03)|(np.asarray(SHEM)>0.05)|(band>0.05)
thin=cov&((lum8-op)>float(os.environ.get('OV_LINE_K','0.45'))*med8)&~keep
thin=cv2.dilate(thin.astype(np.uint8),np.ones((3,3),np.uint8))>0
blk=blk|thin; print('helle Foto-Linien ersetzt',int(thin.sum()))
mb=cv2.GaussianBlur(lum8,(0,0),15)+1; CL=float(os.environ.get('OV_CLAMP','1.4'))
ov_=cov&~keep&(lum8>CL*mb); fac=np.where(ov_,CL*mb/np.maximum(lum8,1),1.0)
b8=np.clip(b8.astype(np.float32)*fac[...,None],0,255).astype(np.uint8); print('Glanzspitzen gedeckelt',int(ov_.sum()))
b8=cv2.inpaint(b8,blk.astype(np.uint8),6,cv2.INPAINT_TELEA); base=b8.astype(np.float32)/255.
print('schwarze Texel ersetzt',int(blk.sum()),'Median',round(med*255,1))
# Waschbild an Seiten/Rücken wie Katalog: farbneutral und feinkörnig (grobe Flecken im mittleren Frequenzband dämpfen)
wb=ss(-0.6,-0.1,nrm[...,1])*cov*(~keep)
L=base.mean(2); Lf=cv2.GaussianBlur(L,(0,0),1.5); Lm=cv2.GaussianBlur(L,(0,0),float(os.environ.get('OV_MID_S','14')))
KM=float(os.environ.get('OV_MID_K','0.45')); Ln=Lm+(Lf-Lm)*(1-(1-KM)*wb)+(L-Lf)
medc=np.median(base[cov&(nrm[...,1]<-0.4)],0); tint=medc/max(medc.mean(),1e-4)
DS=float(os.environ.get('OV_DESAT','0.85'))*np.maximum(wb,0.5*cov)
base=np.clip(base*(Ln/np.maximum(L,1e-4))[...,None]*(1-DS[...,None])+(Ln[...,None]*tint)*DS[...,None],0,1)
print('Waschbild beruhigt, Tönung',tint.round(3))
Image.fromarray((base*255).round().astype(np.uint8)).save(D+'tex_new.png')
Image.fromarray((np.clip(h,0,1)*65535).astype(np.uint16)).save(D+'height.png')
print('Katalogsicht',round(float(ok.sum()/cov.sum()),3),'Stoff sRGB',(alb[ok].mean(0)*255).round(1),'Ersatz',(fb[cov&~ok].mean(0)*255).round(1))
if os.environ.get('OV_PROBE'):
    yy_,xx_=[int(a) for a in os.environ['OV_PROBE'].split(',')]
    print('PROBE hem',float(base_hem[0][yy_,xx_]),'fold',float(base_hem[1][yy_,xx_]),'SHEM',float(np.asarray(SHEM)[yy_,xx_]) if np.ndim(SHEM) else SHEM,'band',float(band[yy_,xx_]),'wc',float(wc[yy_,xx_]),'alb',alb[yy_,xx_].round(3))
