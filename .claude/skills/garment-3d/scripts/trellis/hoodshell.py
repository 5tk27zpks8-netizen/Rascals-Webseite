# Kapuze hinten/seitlich neu konstruiert (statt verformter TRELLIS-Lappen): Profilkurven je Winkel vom Öffnungsrand
# nach außen über den Beutel bis zur U-Unterkante, Maße aus dem Katalogfoto (Folie 7 Rückansicht).
# Altes Netz wird nur unter die neue Fläche gelegt. Neue UV-Insel, Atlas 2560 (alte Inseln ×0,8 = gleiche Texeldichte).
import bpy,os,math,numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from scipy.interpolate import PchipInterpolator
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'
E=lambda k,d: float(os.environ.get(k,d))
CY=0.05; PE=E('SH_PE','122'); NP=193
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data; M=np.array(ob.matrix_world); Mi=np.linalg.inv(M)
V=np.array([v.co for v in me.vertices]); V=(np.c_[V,np.ones(len(V))]@M.T)[:,:3]
me.calc_loop_triangles(); T=np.array([t.vertices[:] for t in me.loop_triangles])
# --- Schnitte des alten Netzes je Winkel (0 = hinten, 90 = +x, 180 = vorn)
A=V[T]-np.array([0,CY,0])
def cut(ph):
    a=math.radians(ph); dr=np.array([math.sin(a),math.cos(a),0]); n=np.array([math.cos(a),-math.sin(a),0])
    s=A@n; m=(s.min(1)<0)&(s.max(1)>0); out=[]
    for tri,ss_ in zip(A[m],s[m]):
        p=[]
        for i in range(3):
            j=(i+1)%3
            if (ss_[i]<0)!=(ss_[j]<0): t=ss_[i]/(ss_[i]-ss_[j]); q=tri[i]+t*(tri[j]-tri[i]); p.append((q@dr,q[2]))
        if len(p)==2 and max(p[0][0],p[1][0])>0.03: out.append(p)
    return np.array(out)
def rout(seg,z):
    lo=seg[:,:,1].min(1); hi=seg[:,:,1].max(1); m=(lo<=z)&(hi>z)
    if not m.any(): return np.nan
    s=seg[m]; t=(z-s[:,0,1])/(s[:,1,1]-s[:,0,1]+1e-12); return (s[:,0,0]+t*(s[:,1,0]-s[:,0,0])).max()
phis=np.linspace(-PE,PE,NP); ap=np.abs(phis)
rA=np.zeros(NP); zA=np.zeros(NP); zg=np.arange(0.18,0.50,0.004); RO=np.full((NP,len(zg)),np.nan)
for i,ph in enumerate(phis):
    seg=cut(ph); P=seg.reshape(-1,2); q=P[P[:,0]>0.055]; k=q[:,1].argmax(); zA[i]=q[k,1]; rA[i]=np.median(q[q[:,1]>zA[i]-0.004,0])
    RO[i]=[rout(seg,z) for z in zg]
rA=gaussian_filter1d(rA,4,mode='nearest'); zA=gaussian_filter1d(zA,4,mode='nearest')+0.004*(1-np.clip((ap-95)/20,0,1))
# --- Zielmaße
arc=PchipInterpolator([0,.05,.10,.133,.155,.172,.183,.30],[.505,.502,.494,.485,.472,.457,.440,.30])   # Oberkante Katalog
sp=np.abs(np.sin(np.radians(phis))); zA=np.minimum(zA,arc(np.clip(rA*sp,0,.3)))
xU=[0,0.035,0.0625,0.105,0.118,0.163,0.200,0.215]; zU=[0.2640,0.2648,0.2700,0.2945,0.302,0.3345,0.367,0.380]
U=PchipInterpolator(xU,zU)
Rm=PchipInterpolator([0,20,40,60,80,100,PE],[E('SH_RB','0.178'),0.190,0.216,0.229,0.211,0.203,0.190])(ap)
zM=PchipInterpolator([0,40,65,80,100,PE],[E('SH_ZM','0.335'),0.352,0.382,0.388,0.392,0.385])(ap)
# Körperradius (ohne Kapuzenlappen) und Unterkante
rB=np.zeros(NP); zB=np.zeros(NP)
for i,ph in enumerate(ap):
    s=math.sin(math.radians(ph)); body=RO[i]
    if ph<58:
        rb=np.nanmin(body[(zg>0.20)&(zg<0.27)]); z=0.27
        for _ in range(20):
            rloc=max(rb,np.interp(z,zg,np.where(np.isnan(body),rb,body)) if ph>48 else rb); z=float(U(min(rloc*s,0.215)))
        rB[i]=rloc; zB[i]=z
    else:
        w=(zg>0.325)&(zg<0.402); j=np.nanargmin(np.where(w,body,np.nan)); rB[i]=body[j]; zB[i]=zg[j]
rB=gaussian_filter1d(rB,3,mode='nearest'); zB=gaussian_filter1d(zB,3,mode='nearest')
def bez(p,n):
    t=np.linspace(0,1,n)[:,None]; p=np.array(p); return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
ss0=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
NS=96; G=np.zeros((NP,NS,2)); SM=np.zeros((NP,NS)); 
for i in range(NP):
    a,za,b,zb,m,zm=rA[i],zA[i],rB[i],zB[i],Rm[i],zM[i]; zm=max(zm,zb+0.012)
    inn=np.array([[a+0.004,za-0.050],[a-0.013,za-0.036],[a-0.0155,za-0.016],[a-0.009,za-0.003]])
    # Profil Rand -> Beutel: hinten schräg abfallend, seitlich steil mit Auslauf nach unten (Silhouette Katalog)
    w=ss0(30,72,ap[i]); K=np.array([[0,0],[.16,.10],[.46,.33],[.80,.66],[1,1]])*(1-w)+np.array([[0,0],[.40,.12],[.58,.34],[.72,.68],[1,1]])*w
    kt=np.r_[0,np.cumsum(np.hypot(np.diff(K[:,0])*(m-a),np.diff(K[:,1])*(za-zm)))]; q_=np.linspace(0,kt[-1],60)
    up=np.c_[a+(m-a)*PchipInterpolator(kt,K[:,0])(q_), za-(za-zm)*PchipInterpolator(kt,K[:,1])(q_)]
    lo=bez([(m,zm),(m,zm-0.62*(zm-zb)),(b+0.50*(m-b),zb-0.007),(b-0.002,zb-0.001)],40)
    tail=np.array([[b-0.012,zb+0.004],[b-0.026,zb+0.012]])
    pl=np.vstack([inn,up,lo[1:],tail]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pl,axis=0),axis=1))]
    Lt=L[4]; q=np.linspace(0,L[-1],NS); G[i]=np.c_[np.interp(q,L,pl[:,0]),np.interp(q,L,pl[:,1])]; SM[i]=q-Lt   # s=0 am Öffnungsrand, außen positiv
for i in range(NP):
    za_c=arc(np.clip(G[i,:,0]*sp[i],0,.3)); q=(SM[i]>-0.004)&(G[i,:,1]>0.43); G[i,q,1]=np.minimum(G[i,q,1],za_c[q])
G=gaussian_filter(G,(1.5,1.6,0),mode='nearest')
# vorn (|phi|>95) in die alte Außenfläche übergehen
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
wF=ss(94,112,ap); dive=ss(PE-14,PE,ap)
for i in range(NP):
    if wF[i]>0:
        o=RO[i]; ok=~np.isnan(o); r0=np.interp(G[i,:,1],zg[ok],o[ok]); 
        use=(SM[i]>0.006)&(G[i,:,1]>zB[i]+0.003)&(np.arange(NS)<G[i,:,1].argmin()); G[i,use,0]=(1-wF[i])*G[i,use,0]+wF[i]*r0[use]
G=gaussian_filter(G,(1.0,0.8,0),mode='nearest')
Gs=G.copy()   # sichtbare Fläche (zum Unterlegen des alten Netzes)
for i in range(NP):   # Ende der Fläche läuft in die Stofflippe hinein (kein sichtbarer Absatz)
    c=np.array([rA[i],0.5*(zA[i]+zB[i])]); G[i]=c+(G[i]-c)*(1-0.40*dive[i])
th=np.radians(phis)[:,None]
P3=np.dstack([G[...,0]*np.sin(th),CY+G[...,0]*np.cos(th),G[...,1]])
# weiche Stofffalten: wenige große Wellen + Nahtrillen bei x=±62,5 mm
du=np.gradient(P3,axis=0); dv=np.gradient(P3,axis=1); N=np.cross(dv,du); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9
mid=P3[NP//2,NS//2]; 
if (N[NP//2,NS//2]@np.array([0,1,0]))<0: N=-N
rng=np.random.default_rng(11); n1=gaussian_filter(rng.standard_normal((NP,NS)),(9,16)); n1/=n1.std()
smax=SM[:,-1:]; env=ss(0.03,0.09,SM)*(1-ss(0.75,0.98,SM/smax))*(1-wF[:,None])
X=P3[...,0]; seam=np.exp(-((np.abs(X)-0.0625)/0.0035)**2)*ss(0,0.004,SM)*(ap[:,None]<60)
rimb=np.exp(-((SM-0.026)/0.0035)**2)*(1-ss(100,116,ap))[:,None]
# zwei weiche Schrägfalten und leichte Mittelwölbung wie im Katalogfoto
def ln(x0,z0,x1,z1,w):
    d=np.array([x1-x0,z1-z0]); L=np.hypot(*d); d=d/L; qx=np.abs(X)-x0; qz=P3[...,2]-z0; t=np.clip(qx*d[0]+qz*d[1],0,L)
    return np.exp(-(((qx-t*d[0])**2+(qz-t*d[1])**2)/w**2))
drape=(-ln(0.150,0.420,0.070,0.318,0.020)+0.55*ln(0.175,0.385,0.105,0.310,0.018)+0.45*np.exp(-(X/0.045)**2-((P3[...,2]-0.375)/0.030)**2)-0.35*np.exp(-(X/0.05)**2-((P3[...,2]-0.430)/0.020)**2))*env*(ap[:,None]<95)
off=E('SH_DRAPE','0.0055')*drape+E('SH_FOLD','0.0014')*n1*env-0.0012*seam-0.0010*rimb+0.0012*(1-ss(0.022,0.027,SM))*ss(0,0.005,SM)*(1-ss(100,116,ap))[:,None]
P3=P3+N*off[...,None]
# --- altes Netz unter die neue Fläche legen
Q=V-np.array([0,CY,0]); r=np.hypot(Q[:,0],Q[:,1]); ph=np.degrees(np.arctan2(Q[:,0],Q[:,1]))
fi=np.clip((ph+PE)/(2*PE)*(NP-1),0,NP-1); i0=np.floor(fi).astype(int); i1=np.minimum(i0+1,NP-1); f=fi-i0
zt=np.arange(0.20,0.52,0.002); RS=np.full((NP,len(zt)),np.nan)
for i in range(NP):
    o=(SM[i]>=0)&(np.arange(NS)<NS-3); g=Gs[i][o]
    for a,b in zip(g[:-1],g[1:]):
        lo,hi=min(a[1],b[1]),max(a[1],b[1]); k=np.where((zt>=lo-1e-9)&(zt<=hi+0.002))[0]
        for kk in k:
            t=np.clip((zt[kk]-a[1])/(b[1]-a[1]+1e-12),0,1); v=a[0]+t*(b[0]-a[0]); RS[i,kk]=v if np.isnan(RS[i,kk]) else max(RS[i,kk],v)
def samp(z):
    kz=np.clip(np.round((z-zt[0])/0.002).astype(int),0,len(zt)-1); a,b=RS[i0,kz],RS[i1,kz]; return np.where(np.isnan(a),b,np.where(np.isnan(b),a,a*(1-f)+b*f))
gap=0.008*(1-ss(PE-14,PE-2,np.abs(ph))); act=(np.abs(ph)<PE)
rs=samp(V[:,2]); zb_=zB[i0]*(1-f)+zB[i1]*f; za_=zA[i0]*(1-f)+zA[i1]*f; ra_=rA[i0]*(1-f)+rA[i1]*f
c1=act&~np.isnan(rs)&(V[:,2]>zb_+0.002)&(r>rs-gap); rn=np.where(c1,rs-gap,r)
zn=np.where(act&(rn>ra_-0.03)&(V[:,2]>za_-gap)&(rn<ra_+0.03),za_-gap,V[:,2])
rs2=samp(zn); c2=act&~np.isnan(rs2)&(zn>zb_+0.002)&(rn>rs2-gap); rn=np.where(c2,rs2-gap,rn)
k=rn/np.maximum(r,1e-6); V2=V.copy(); V2[:,0]=Q[:,0]*k; V2[:,1]=CY+Q[:,1]*k; V2[:,2]=zn
print('Kapuze neu: altes Netz untergelegt',int((np.abs(V2-V).max(1)>1e-5).sum()),'Punkte')
W=(np.c_[V2,np.ones(len(V2))]@Mi.T)[:,:3]; nor=[l.normal.copy() for l in me.loops]
for v,p in zip(me.vertices,W): v.co=p
# --- Atlas: alte UV ×0,8 (unten links), neue Insel oben
uvl=me.uv_layers.active.data
for d in uvl: d.uv=(d.uv[0]*0.8,d.uv[1]*0.8)
RECT=(0.008,0.822,0.36,0.988)   # u0,v0,u1,v1
img=[i for i in bpy.data.images if i.size[0]>0][0]; w0,h0=img.size; px=np.array(img.pixels[:]).reshape(h0,w0,4)
n2=int(round(w0/0.8)); big=np.zeros((n2,n2,4),np.float32); big[...,:3]=np.median(px[...,:3].reshape(-1,3),0); big[...,3]=1; big[:h0,:w0]=px
im2=bpy.data.images.new('atlas',n2,n2,alpha=False); im2.pixels=big.ravel().tolist(); im2.pack(); img.user_remap(im2)
# --- neue Fläche als Teil desselben Netzes
verts=(np.c_[P3.reshape(-1,3),np.ones(NP*NS)]@Mi.T)[:,:3]; faces=[]; fuv=[]
uu=np.linspace(RECT[0],RECT[2],NP); vv=np.linspace(RECT[3],RECT[1],NS)
flip=None
for i in range(NP-1):
    for j in range(NS-1):
        faces.append((i*NS+j,i*NS+j+1,(i+1)*NS+j+1,(i+1)*NS+j)); fuv+= [(uu[i],vv[j]),(uu[i],vv[j+1]),(uu[i+1],vv[j+1]),(uu[i+1],vv[j])]
c=P3; e1=c[NP//2,NS//2+1]-c[NP//2,NS//2]; e2=c[NP//2+1,NS//2]-c[NP//2,NS//2]
if np.cross(e1,e2)[1]<0:
    faces=[f_[::-1] for f_ in faces]; fuv=[x for q in range(0,len(fuv),4) for x in fuv[q:q+4][::-1]]
sm=bpy.data.meshes.new('kapuze'); sm.from_pydata(verts.tolist(),[],faces); lay=sm.uv_layers.new(name=me.uv_layers.active.name)
lay.data.foreach_set('uv',np.array(fuv,np.float32).ravel()); sm.materials.append(ob.active_material)
so=bpy.data.objects.new('kapuze',sm); so.matrix_world=ob.matrix_world; bpy.context.scene.collection.objects.link(so)
for p in list(me.polygons)+list(sm.polygons): p.use_smooth=True
if me.has_custom_normals:
    bpy.context.view_layer.objects.active=ob; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
# Normalen flächengewichtet über gleiche Positionen (keine UV-Nahtkanten)
def weld(m):
    m.update(); from mathutils import Vector; acc={}; key=lambda c:(round(c.x,5),round(c.y,5),round(c.z,5))
    for f_ in m.polygons:
        n=f_.normal*f_.area
        for vi in f_.vertices: k_=key(m.vertices[vi].co); acc[k_]=acc.get(k_,Vector((0,0,0)))+n
    m.normals_split_custom_set_from_vertices([acc[key(v.co)].normalized() if key(v.co) in acc and acc[key(v.co)].length>0 else v.normal for v in m.vertices])
weld(me); weld(sm)
bpy.ops.object.select_all(action='DESELECT'); so.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active=ob; bpy.ops.object.join()
np.savez(D+'shell.npz',ux=xU,uz=zU,rect=np.array(RECT),s=SM.astype(np.float32),x=P3[...,0].astype(np.float32),z=P3[...,2].astype(np.float32),phi=phis.astype(np.float32),smax=smax)
for zt_,xt in ((.484,.133),(.462,.181),(.440,.184),(.419,.187),(.397,.192),(.381,.207),(.367,.200)):
    k=np.abs(P3[...,2]-zt_)<0.004; print('Silhouette z %.3f Katalog %.3f Modell %.3f'%(zt_,xt,np.abs(P3[...,0][k]).max()))
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
print('Kapuze neu: Flächen',len(faces),'Breite %.3f'%(P3[...,0].max()-P3[...,0].min()),'z %.3f-%.3f'%(P3[...,2].min(),P3[...,2].max()))
