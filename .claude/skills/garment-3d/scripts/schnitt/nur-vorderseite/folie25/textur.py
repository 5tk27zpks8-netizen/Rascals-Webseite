# Folie 25: Textur für das ärmellose weiße Shirt. Rechnet in logarithmischen, verstärkten Werten (vor.py), am Ende zurück auf Weiß.
# Falten: Fotolage je Texel. Nähte: gezeichnet nach dem im Foto gemessenen Abstand (Blende 24 mm, Saum 27 mm), rundum gleich.
import numpy as np, cv2, os, json
from PIL import Image
from scipy.ndimage import map_coordinates, distance_transform_edt as edt, gaussian_filter1d as g1
from scipy.spatial import cKDTree
import netz as N
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
E=lambda k,d: float(os.environ.get(k,d)); W,H=N.ATW,N.ATH
bl=lambda A,s: cv2.GaussianBlur(A.astype(np.float32),(0,0),s); ga=lambda x,m,s: np.exp(-0.5*((x-m)/s)**2)
def grob(A,s): k=4; B=cv2.resize(A.astype(np.float32),(W//k,H//k),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(B,(0,0),s/k),(W,H),interpolation=cv2.INTER_CUBIC)
def raster(uv,vals):
    n,m=uv.shape[:2]; out=np.zeros((H,W,vals.shape[-1]),np.float32); hit=np.zeros((H,W),bool); q=np.c_[uv[...,0].ravel()*W-0.5,uv[...,1].ravel()*H-0.5]; v=vals.reshape(-1,vals.shape[-1])
    i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(i*m+j).ravel(); T=np.r_[np.c_[a,a+1,a+m+1],np.c_[a,a+m+1,a+m]]
    for t in T:
        p=q[t]; x0,y0=np.floor(p.min(0)-0.01).astype(int); x1,y1=np.ceil(p.max(0)+0.01).astype(int); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); b=((p[2,1]-p[0,1])*(X-p[0,0])-(p[2,0]-p[0,0])*(Y-p[0,1]))/d; c=((p[1,0]-p[0,0])*(Y-p[0,1])-(p[1,1]-p[0,1])*(X-p[0,0]))/d; k=(b>=-0.02)&(c>=-0.02)&(b+c<=1.02)&(X>=0)&(Y>=0)&(X<W)&(Y<H)
        if k.any(): B,C=b[k][:,None],c[k][:,None]; out[Y[k],X[k]]=v[t[0]]*(1-B-C)+v[t[1]]*B+v[t[2]]*C; hit[Y[k],X[k]]=True
    return out,hit
# --- Faltenbild je Seite: Foto minus breite Lichtverteilung, Nähte vorher aus dem Foto genommen
def faltenbild(n):
    lg=np.load({'front':'front_leer','back':'back'}[n]+'.npy').astype(np.float32); al=np.array(Image.open(n+'_rgba.png').split()[-1])>127
    weg=np.zeros(al.shape,np.uint8)
    if n=='front':
        for k_,w_ in (('armL',62),('armR',62),('hem',84)): cv2.polylines(weg,[np.round(N_F(k_)*16).astype(np.int32)],False,1,thickness=w_,shift=4)
        cv2.polylines(weg,[np.round(N_F('neck')*16).astype(np.int32)],False,1,thickness=16,shift=4); cv2.fillPoly(weg,[np.round(N_F('neck')*16).astype(np.int32)],1,shift=4)
        weg=np.minimum(weg,1)
    gut=cv2.erode(al.astype(np.uint8),np.ones((11,11)))>0; gut&=weg==0
    w=gut.astype(np.float32); f=lambda s: cv2.GaussianBlur(lg*w,(0,0),s)/np.maximum(cv2.GaussianBlur(w,(0,0),s),1e-4)
    f0=f(6); f1=f(24); s0=cv2.GaussianBlur(w,(0,0),6); k=np.clip((s0-.02)/.25,0,1); fill=f1*(1-k)+f0*k; m=cv2.GaussianBlur(w,(0,0),3); m=np.clip(m*2-1,0,1)*w; v=lg*m+fill*(1-m)
    if n=='front':   # Falten bis an den Umriss: am Rand den letzten guten Wert der Zeile halten statt weichzuzeichnen
        lz=cv2.GaussianBlur(lg*w,(0,0),2.2)/np.maximum(cv2.GaussianBlur(w,(0,0),2.2),1e-3); yA=int(N_F('AL')[1])+20; yH=int(N_F('hem')[0][1])-6; X_=np.arange(al.shape[1])
        h_=np.zeros_like(v)
        for y_ in range(yA,yH):
            q=np.where(gut[y_])[0]
            if len(q)>40: h_[y_]=np.interp(X_,np.r_[q[0]+5,q[-1]-5],lz[y_][[q[0]+5,q[-1]-5]]); m1=np.clip(np.maximum(q[0]+9-X_,X_-q[-1]+9)/8.,0,1); wy=min(1,(y_-yA)/24.,(yH-y_)/24.); v[y_]+=(h_[y_]-v[y_])*m1*max(wy,0)
    a1=np.ones_like(v); breit=cv2.GaussianBlur(np.where(al,v,f(60)),(0,0),70); mitte=cv2.GaussianBlur(v,(0,0),26)
    b6=cv2.GaussianBlur(v,(0,0),5); fein,mit=v-b6,b6-mitte; amp=lambda x,s: cv2.GaussianBlur(np.abs(x),(0,0),s)   # Bildrauschen des kleinen Fotos (Flecken) weg, echte Falten bleiben
    if n=='front': fein=fein*ss(.012,.045,amp(fein,7)); mit=mit*ss(.022,.075,amp(mit,16))
    if n=='front': yy=np.arange(al.shape[0])[:,None]; q=1-.22*ss(285*2.4+66,300*2.4+66,yy); fein,mit=fein*q,mit*q
    return fein+mit+(mitte-breit)*E('TEE_BREIT',.75)
G_=globals(); 
def N_F(k):
    if 'MF' not in G_:
        d=dict(F={},B={}); src=open('form.py').read(); from scipy.ndimage import gaussian_filter1d
        def mir(P,c): P=np.atleast_2d(np.array(P,float)).copy(); P[:,0]=c-P[:,0]; return P
        ns=dict(F=d['F'],B=d['B'],np=np,gaussian_filter1d=gaussian_filter1d,mir=mir); exec(open('masse.py').read(),ns); G_['MF']=d['F']
    return MF[k]
PH={n:faltenbild(n) for n in ('front','back')}
for n in PH: a=np.array(Image.open(n+'_rgba.png').split()[-1])>127; print(n,'Falten p2,50,98',np.percentile(PH[n][a],[2,50,98]).round(3)); cv2.imwrite('falten_%s.png'%n,np.clip(128+PH[n]*120,0,255)*a)
# --- Lage je Texel
bog=lambda A,ax: np.concatenate([np.zeros((1,A.shape[1])) if ax==0 else np.zeros((A.shape[0],1)),np.cumsum(np.linalg.norm(np.diff(A,axis=ax),axis=2),axis=ax)],ax)
ATT=np.zeros((H,W,12),np.float32); INS=np.zeros((H,W),np.int8); NS=N.NS; i0,i1=int(N.F['i0']),int(N.F['i1'])
for k,t in enumerate(N.T):
    X=N.X[t]; Ph=N.F[t+'_Ph']; nr,nc=X.shape[:2]; R_=np.arange(NS-1,nr); feld=[]
    def abst(P,ziel):   # Abstand auf dem Netz (über dicht abgetastete Kante), dazu Lauflänge der Kante
        fe=np.linspace(0,1,8)[:,None]; Q=np.vstack([a*(1-fe)+b*fe for a,b in zip(P[:-1],P[1:])]); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; d,i=cKDTree(Q).query(ziel); return d,l[i]
    lang,hoch=bog(X,1),bog(X,0); dh=hoch; dS=np.minimum(lang,lang[:,-1:]-lang); dS=np.where(np.arange(nr)[:,None]<NS+8,dS,9.); sL=abst(X[0],X)[1]
    dA=np.full((nr,nc),9.); sA=np.zeros((nr,nc))
    for c0 in (0,-1): d,l=abst(X[R_,c0],X); m=d<dA; dA=np.where(m,d,dA); sA=np.where(m,l+(1 if c0 else 0),sA)
    dT=np.full((nr,nc),9.); sT=np.zeros((nr,nc))
    for q_ in (np.arange(0,i0+1),np.arange(i1,nc)): d,l=abst(X[-1,q_],X); m=d<dT; dT=np.where(m,d,dT); sT=np.where(m,l,sT)
    o,h=raster(N.UVN[t],np.dstack([Ph[...,:2],X,dh,dS,dA,dT,sA,sL,np.broadcast_to(N.X[t][...,0:1]*0+(np.arange(nc)[None,:,None]>nc/2),(nr,nc,1))])); ATT[h]=o[h]; INS[h]=k+1
kr=N.KR; nk,mk=kr.shape[:2]; kr2=np.concatenate([kr,kr[:1]]); prof=N.F['prof'][:,0]; pj=np.broadcast_to(np.arange(mk)[None,:,None],(nk+1,mk,1))
o,h7=raster(N.KUV,np.dstack([kr2,np.broadcast_to(prof[None,:,None],(nk+1,mk,1)),pj,np.broadcast_to(N._l[:,None,None],(nk+1,mk,1))])); K=np.zeros((H,W,6),np.float32); K[h7]=o[h7]; INS[h7]=7
ok=INS>0; ix=edt(~ok,return_distances=False,return_indices=True); g=lambda A: A[ix[0],ix[1]]; ins,AT,K=g(INS),g(ATT),g(K); ru=ins<7
px,py=AT[...,0],AT[...,1]; PO=np.where(ru[...,None],AT[...,2:5],K[...,:3]); dh,ds,da,dt,sa,sl=[AT[...,j] for j in range(5,11)]; rechts=AT[...,11]>.5
MED=np.log(60.); L=np.zeros((H,W),np.float32)
for k,n in ((1,'front'),(2,'back')): m=ins==k; L[m]=map_coordinates(PH[n],[py[m],px[m]],order=1,mode='nearest')*E('TEE_FF' if k==1 else 'TEE_FB',1.15)
# Falten laufen über die Seitennaht: beide Seiten treffen sich in der Mitte, Unterschied klingt nach hinten aus
z=PO[...,2]; zb=np.linspace(-.45,.20,326)
for re in (False,True):
    pr=[]
    for k in (1,2): m=(ins==k)&(rechts==re)&(ds<0.012); b=np.clip(np.digitize(z[m],zb)-1,0,324); c=np.bincount(b,minlength=325); v=np.bincount(b,weights=L[m],minlength=325); pr.append(g1(v,3)/np.maximum(g1(c.astype(float),3),1e-6))
    zc=0.5*(zb[1:]+zb[:-1]); mi=.80*pr[0]+.20*pr[1]
    for k in (1,2): m=(ins==k)&(rechts==re); L[m]+=(np.interp(z[m],zc,mi-pr[k-1])*np.exp(-(ds[m]/(.040 if k==1 else .085))**2)*(1-ss(.05,.12,z[m])))
# Hauptfalten, die im Foto am Umriss ankommen, laufen über die Seitennaht und werden nach hinten schwächer (Höhe aus der Fotozeile)
sg=np.where(ins==1,-ds,ds)
for re,yb,ne,va,ha,bb,am in ((True,274,-.10,.075,.13,.0085,.30),(True,221,-.32,.070,.10,.0065,.22),(True,136,-.20,.080,.10,.0060,.27),(True,150,-.34,.065,.08,.0070,.17),(True,300,.05,.08,.06,.0095,.10),
                             (False,216,-.30,.075,.12,.0075,.30),(False,266,-.08,.080,.12,.0080,.26),(False,140,-.22,.078,.11,.0060,.26),(False,157,-.36,.060,.07,.0070,.16),(False,241,-.16,.05,.07,.0060,.13)):
    zc=(518-(66+2.4*yb))/870+.004+ne*sg-1.1*np.maximum(sg,0)**2*np.sign(-ne); u=(zc-z)/(bb*(1+4*np.abs(sg))); e_=np.where(sg<0,np.clip(1+sg/va,0,1),np.clip(1-sg/ha,0,1)); e_=e_*e_*(3-2*e_)*np.where(sg<0,.35+.65*np.clip(1+sg/va,0,1),1)
    L+=(ru*(rechts==re)*(ds<.14)*am*e_*(.62*np.exp(-.5*((u+.85)/.75)**2)-1.0*np.exp(-.5*np.where(u<.45,(u-.45)/.42,(u-.45)/1.25)**2))).astype(np.float32)
# --- Nähte
nah=np.zeros((H,W),np.float32); rel=np.zeros((H,W),np.float32); M=lambda x: x*ru
wob=lambda s,a=.00007: a*np.sin(s*310)+.6*a*np.sin(s*997+2)
def stich(s,p=.0031): return .5+.5*np.cos(2*np.pi*s/p)   # Einzelstiche
DB=E('TEE_DB',.0235); d=da+wob(sa); ob=ss(.006,.020,dt) if 0 else 1.
nah+=M(-.62*ga(d,DB,.0009)-.26*ga(d,DB+.0016,.0016)+.20*ga(d,DB-.0022,.0014)-.13*ga(d,DB-.0042,.0006)*(.35+.65*stich(sa)))      # Ansatznaht der Blende
rel+=M(1.0*(1-ss(DB-.0016,DB+.0004,d))-.55*ga(d,DB,.0009)-.22*ga(d,DB-.0042,.0006)*stich(sa))
nah+=M(.14*ga(da,.0005,.0009)-.10*ga(da,.0045,.0022))   # Umbruch an der Kante
DH_=E('TEE_DHN',.0265); d=dh+wob(sl)
nah+=M((-.42*ga(d,DH_,.0010)-.16*ga(d,DH_-.0024,.0022)+.30*ga(d,DH_+.0030,.0020)-.16*ga(d,DH_-.0060,.0006)*(.3+.7*stich(sl)))+.12*ga(dh,.0004,.0009)-.07*ga(dh,.0036,.0020))
rel+=M(.7*(1-ss(DH_-.0012,DH_+.0010,d))-.4*ga(d,DH_,.0010)-.22*ga(d,DH_-.0060,.0006)*stich(sl))
fr=(da>DB+.001)*(dh>DH_+.001); sd=ds+0*z
nah+=M((-.24*ga(ds,0,.0010)+.07*ga(ds,.0030,.0014))*np.where(fr,1,.55)); rel+=M(-.6*ga(ds,0,.0010))
fr2=da>DB+.001; nah+=M((-.24*ga(dt,0,.0010)+.07*ga(dt,.0032,.0014))*np.where(fr2,1,.5)); rel+=M(-.6*ga(dt,0,.0010))
# leichte Zugfältchen quer an der Blende und am Saum
r=np.random.default_rng(3)
def welle(s,skal,seed): q=np.random.default_rng(seed); return sum(q.uniform(.5,1)*np.sin(2*np.pi*s/(skal*q.uniform(.6,1.7))+q.uniform(0,6.3)) for _ in range(6))/2.2
nah+=M(.045*welle(sa,.021,5)*np.exp(-((da-DB)/.0075)**2)+.035*welle(sl,.026,8)*np.exp(-((dh-DH_)/.008)**2))
# Schatten am Kragen auf dem Stoff
dn=cv2.resize(cKDTree(N.F['seam']).query(PO[::4,::4],workers=4)[0].astype(np.float32),(W,H)); sn=0
nah+=M(-.38*np.exp(-dn/.0028)-.13*np.exp(-dn/.012))
L=L*np.where(ru,1-.0*dn,0)+nah
# --- Kragen
pk,jk,sk=K[...,3],K[...,4],K[...,5]; innen=ss(9.3,10.6,jk); rw=np.cos((sk+wob(sk,.00016))*2*np.pi/.0026)
kra=.030*np.sign(rw)*np.abs(rw)**.7*ss(.10,.2,pk)*(1-innen)-.30*ga(pk,0,.026)-.09*ga(pk,.13,.05)+.05*ga(pk,.62,.2)+.10*ga(pk,.95,.06)*(1-innen)
kra=kra+innen*(-(E('TEE_KI',.55)+.75*ss(.02,.09,np.abs(PO[...,0]))))+.03*rw*innen
L=np.where(ru,L,kra); rel=np.where(ru,rel,.35*rw*ss(.1,.2,pk)*(1-innen)-.8*ga(pk,0,.03))
# --- Stoff: feiner Jersey, Maschenstäbchen kaum sichtbar
z0=np.random.default_rng(4).normal(0,1,(H,W)).astype(np.float32); nn=lambda A: A/A.std(); f1=nn(bl(z0,.8)); f2=nn(cv2.GaussianBlur(np.roll(z0,99,0),(0,0),sigmaX=1.1,sigmaY=3.6)); f3=nn(grob(np.roll(z0,377,1),26))
korn=.034*f1+.016*f2+.016*f3; L=L+korn*E('TEE_KORN',1.0)
L=np.clip(L,-2.2,.75)+MED
LG=json.load(open('lage.json')); WE=lambda l: LG['weiss']*E('TEE_HELL',.93)*np.exp((l-MED)/LG['G']); C=WE(L); Image.fromarray(np.clip(np.repeat(C[...,None],3,2)*np.array([1.0,1.0,1.003]),0,255).astype(np.uint8)[::-1]).save('tex.png')
hh=.30*bl(rel,1.0)+.016*f2+.018*f1; gx=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,1,0)/8; gy=cv2.Sobel(hh.astype(np.float32),cv2.CV_32F,0,1)/8; k=E('TEE_NRM',2.2); n=np.dstack([-gx*k,-gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*.5+.5)*255).round().astype(np.uint8)[::-1]).save('normal.png')
_u=np.arange(1024)/1024; _u=np.minimum(_u,1-_u)/1.6; i=WE(MED)*np.exp(.012*f1[:1024,:1024]+.010*f2[:1024,:1024])*E('TEE_IN',.82)*(1.04-.22*ss(.02,.115,_u))[None]; Image.fromarray(np.clip(np.repeat(i[...,None],3,2),0,255).astype(np.uint8)).save('innen.png')
# --- Druck: Lage aus dem Foto; liegt näher an der Kamera als der Umriss, daher etwas kleiner
J=json.load(open('decal.json')); D={}; b_=J['front']; mx,my=(b_['x0']+b_['x1'])/2,(b_['y0']+b_['y1'])/2; gs=E('TEE_DG',.97); b={q:(mx if q[0]=='x' else my)+(b_[q]-(mx if q[0]=='x' else my))*gs for q in b_}
P=N.F['rumpf_v_Ph']; U=(P[...,0]-b['x0'])/(b['x1']-b['x0']); V=1-(P[...,1]-b['y0'])/(b['y1']-b['y0']); m=(U>-.01)&(U<1.01)&(V>-.01)&(V<1.01); i,j=np.where(m); D['uv_v']=np.dstack([U,V]); D['box_v']=np.array([max(i.min()-1,0),min(i.max()+2,len(U)),max(j.min()-1,0),min(j.max()+2,U.shape[1])]); np.savez('druck.npz',**D); print('fertig',W,H)
