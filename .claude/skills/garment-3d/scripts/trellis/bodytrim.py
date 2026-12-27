# Bund und Ärmelbündchen als saubere Rippenflächen neu, Ärmel mit Stauchfalten und Überhang, neue Kordeln/Ösen auf der Kapuze.
import bpy,bmesh,os,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d,gaussian_filter
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'; E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data; MW=ob.matrix_world.copy(); MI=MW.inverted()
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
if me.has_custom_normals:
    bpy.context.view_layer.objects.active=ob; ob.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
bm=bmesh.new(); bm.from_mesh(me); bm.transform(MW); bm.faces.ensure_lookup_table()
# Brust verbreitern: die Achselfalte lag vorn bei x 0.212, im Katalogfoto bei 0.250 (sonst läuft der Druck in die Falte)
CW=E('BT_CHEST',0.036); x0_,xc_,x1_=0.125,0.212,0.360
from scipy.interpolate import PchipInterpolator
wm=PchipInterpolator([0,x0_-0.03,x0_,xc_,xc_+0.03,x1_,x1_+0.03,1],[0,x0_-0.03,x0_,xc_+CW,xc_+0.03+CW*0.80,x1_,x1_+0.03,1])
for v in bm.verts:
    x,y,z=v.co
    w=float(ss(-0.22,-0.05,z)*(1-ss(0.20,0.28,z))*(1-ss(0.00,0.09,y))); ax=abs(x)
    if w>0 and x0_-0.03<ax<x1_: v.co.x=math.copysign(ax+w*(float(wm(ax))-ax),x)
ZH=-0.398; ZC=-0.412      # Ansatz Bund / Bündchen
# --- Inseln unterhalb z=-0.30: Rumpf, Ärmel links/rechts (über Position verschweißt)
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5))
def islands(zc):
    kf={}; low=[f for f in bm.faces if max(v.co.z for v in f.verts)<zc]
    for f in low:
        for v in f.verts: kf.setdefault(key(v),[]).append(f)
    seen=set(); isl=[]
    for f0 in low:
        if f0 in seen: continue
        st=[f0]; seen.add(f0); c=[]
        while st:
            f=st.pop(); c.append(f)
            for v in f.verts:
                for g in kf[key(v)]:
                    if g not in seen: seen.add(g); st.append(g)
        isl.append(c)
    return isl
for ZT in np.arange(-0.24,-0.385,-0.01):
    isl=islands(ZT); bg=[c for c in isl if len(c)>150]; xs_=[np.mean([f.calc_center_median().x for f in c]) for c in bg]
    if any(q>.15 for q in xs_) and any(q<-.15 for q in xs_): break
print('Trennhöhe %.3f'%ZT,[len(c) for c in bg])
isl.sort(key=len,reverse=True); P={}
for c in isl:
    cx=np.mean([f.calc_center_median().x for f in c]); nm='rumpf' if abs(cx)<0.1 else ('R' if cx>0 else 'L')
    print('Insel',nm,len(c),'x %.2f'%cx,'z min %.3f'%min(v.co.z for f in c for v in f.verts)); P.setdefault(nm,[]).extend(c)
def tree(fs):
    vi={}; vs=[]; ps=[]
    for f in fs:
        p=[]
        for v in f.verts:
            if v not in vi: vi[v]=len(vs); vs.append(v.co[:])
            p.append(vi[v])
        ps.append(p)
    return BVHTree.FromPolygons(vs,ps),np.array(vs)
NA=360; th=np.linspace(0,2*np.pi,NA,endpoint=False); sec={}
for nm in ('rumpf','R','L'):
    t,vs=tree(P[nm]); zmin=vs[:,2].min(); rows=[]
    for z in np.arange(ZT-0.012,zmin+0.018,-0.006):
        m=np.abs(vs[:,2]-z)<0.012; q=vs[m]; c=np.array([(q[:,0].min()+q[:,0].max())/2,(q[:,1].min()+q[:,1].max())/2]); r=np.full(NA,np.nan)
        for k,a in enumerate(th):
            d=Vector((math.cos(a),math.sin(a),0)); h=t.ray_cast(Vector((c[0],c[1],z))+d*0.6,-d,0.6)
            if h[0]: r[k]=0.6-h[3]
        ok=~np.isnan(r); r=np.interp(np.arange(NA),np.where(ok)[0],r[ok],period=NA); rows.append((z,c,r))
    sec[nm]=(np.array([a[0] for a in rows]),np.array([a[1] for a in rows]),np.array([a[2] for a in rows]),zmin)
    print(nm,'zmin %.3f'%zmin,'Mitte',rows[-1][1].round(3),'r',rows[-1][2].min().round(3),rows[-1][2].max().round(3))
def at(nm,z,sm):
    Z,C,Rr,_=sec[nm]; w=np.exp(-((Z-z)/0.018)**2); w/=w.sum(); return w@C,gaussian_filter1d(w@Rr,sm,mode='wrap')
# --- Schnitt: unterhalb des Ansatzes alles weg (sauber an der Ebene getrennt)
geomR=set(P['rumpf']); 
def cutpart(fs,z):
    fs=[f for f in fs if f.is_valid]; g=set(fs)
    for f in fs: g.update(f.edges); g.update(f.verts)
    r=bmesh.ops.bisect_plane(bm,geom=list(g),plane_co=(0,0,z),plane_no=(0,0,1),clear_inner=True)
cutpart(P['rumpf'],ZH); cutpart(P['R'],ZC); cutpart(P['L'],ZC)
# --- Ärmel feiner unterteilen, Stauchfalten + Überhang
bm.verts.ensure_lookup_table()
def slv(f): c=f.calc_center_median(); return c.z<0.10 and abs(c.x)>0.235+0.02*max(0,min(1,(c.z+0.05)/0.15))
sf=[f for f in bm.faces if slv(f)]; ed=set(e for f in sf for e in f.edges)
bmesh.ops.subdivide_edges(bm,edges=list(ed),cuts=1,use_grid_fill=True); bm.normal_update()
hf=[f for f in bm.faces if f.calc_center_median().z<-0.335 and abs(f.calc_center_median().x)<0.275]; bmesh.ops.subdivide_edges(bm,edges=list(set(e for f in hf for e in f.edges)),cuts=1,use_grid_fill=True); bm.normal_update()
ax={}
for s,nm in ((1,'R'),(-1,'L')):
    vs=np.array([v.co[:] for v in bm.verts if v.co.x*s>0.235 and v.co.z<0.12]); zz=np.arange(-0.41,0.121,0.01)
    C=np.array([[np.median([vs[m][:,0].min(),vs[m][:,0].max()]),(vs[m][:,1].min()+vs[m][:,1].max())/2] if (m:=np.abs(vs[:,2]-z)<0.012).any() else [np.nan]*2 for z in zz]); ax[s]=(zz,gaussian_filter1d(C,3,axis=0,mode='nearest'))
acc={}
for f in bm.faces:
    n=f.normal*f.calc_area()
    for v in f.verts: k=key(v); acc[k]=acc.get(k,Vector((0,0,0)))+n
# Ärmelgrund erst glätten (harte Alt-Falten), dann neue Falten
lab={}
for c in islands(ZT-0.002):
    q=np.mean([f.calc_center_median().x for f in c]); w_='T' if abs(q)<0.15 else 'S'
    for f in c:
        for v in f.verts: lab[v]=w_
g2={}
for v in bm.verts:
    if (v.co.z<0.12 and abs(v.co.x)>0.22) or v.co.z<-0.32: g2.setdefault(key(v),[]).append(v)
G2=list(g2.values()); gi={v:i for i,g in enumerate(G2) for v in g}; Pq=np.array([g[0].co[:] for g in G2]); nb=[set() for _ in G2]; rim=set()
for e in bm.edges:
    a,b=e.verts
    if a in gi and b in gi and gi[a]!=gi[b]: nb[gi[a]].add(gi[b]); nb[gi[b]].add(gi[a])
    elif (a in gi)!=(b in gi): rim.add(gi[a] if a in gi else gi[b])
wq=ss(0.235,0.255,np.abs(Pq[:,0]))*(1-ss(0.02,0.10,Pq[:,2]))*ss(ZC+0.0005,ZC+0.004,Pq[:,2]); wq=np.maximum(wq,0.8*(np.abs(Pq[:,0])<0.27)*(1-ss(-0.365,-0.335,Pq[:,2]))*ss(ZH+0.0005,ZH+0.004,Pq[:,2])); ac=np.array([i for i in range(len(G2)) if wq[i]>0.02 and i not in rim]); NB=[np.array(list(nb[i])) for i in ac]
for _ in range(int(E('BT_IT','60'))):
    for lam in (0.5,-0.52): mn=np.array([Pq[q].mean(0) for q in NB]); Pq[ac]+=(mn-Pq[ac])*(lam*wq[ac])[:,None]
for i in ac:
    for v in G2[i]: v.co=Pq[i]
bm.normal_update(); acc={}
for f in bm.faces:
    n=f.normal*f.calc_area()
    for v in f.verts: k=key(v); acc[k]=acc.get(k,Vector((0,0,0)))+n
nv={v:acc[key(v)] for v in bm.verts if key(v) in acc}
AMP=E('BT_AMP','0.0075'); mv=[]
from scipy.ndimage import map_coordinates
FH=np.load(D+'folds.npy'); FA=E('BT_FRONT','1.25')
FHB=np.load(D+'folds_back.npy')
FAB=E('BT_BACK','2.0')
def fback(x,z): return FAB*float(map_coordinates(FHB,[[(489-915*(z+0.007))*2],[(509-938*x)*2]],order=1,mode='nearest')[0])
def ffold(x,z): return FA*float(map_coordinates(FH,[[(489-915*(z+0.007))*2],[(532+938*x)*2]],order=1,mode='nearest')[0])
# Bauch: alte Taschenwulst der TRELLIS-Form glätten, dafür die weichen Falten aus dem Foto
gx_=np.arange(-0.25,0.2501,0.005); gz_=np.arange(-0.40,0.02,0.005)
bv=BVHTree.FromBMesh(bm); GY=np.full((len(gz_),len(gx_)),np.nan)
for i,zq in enumerate(gz_):
    for j,xq in enumerate(gx_):
        hh=bv.ray_cast(Vector((xq,-1,zq)),Vector((0,1,0)))
        if hh[0] is not None and hh[0].y<-0.03: GY[i,j]=hh[0].y
ok=~np.isnan(GY); g0=np.where(ok,GY,0); sg_=(4.5,4.5); GB=gaussian_filter(g0,sg_)/np.maximum(gaussian_filter(ok.astype(float),sg_),1e-3); print('Bauchfläche Lücken',int((~ok).sum()))
smp=lambda A,x,z: float(map_coordinates(A,[[(z+0.40)/0.005],[(x+0.25)/0.005]],order=1,mode='nearest')[0]); g0=np.where(ok,GY,GB)
# --- Vorderfläche des Bauchs neu (die TRELLIS-Form hatte neben der Tasche einen eingerissenen Eingriff)
yl=np.array([-.10,-.08,-.06,-.045,-.03,-.015,0,.014,.024]); zr=np.linspace(-0.045,ZH,62); XS=np.full((2,len(zr),len(yl)),np.nan)
for k,sg_s in enumerate((-1,1)):
    for i,zq in enumerate(zr):
        for j,yq in enumerate(yl):
            h=bv.ray_cast(Vector((0.10*sg_s,yq,max(zq,ZH+0.004))),Vector((sg_s,0,0)))
            if h[0] is not None and 0.195<abs(h[0].x)<0.262: XS[k,i,j]=abs(h[0].x)
from scipy.ndimage import median_filter
XA=[]
for q in XS:
    for j in range(1,q.shape[1]): q[:,j]=np.where(np.isnan(q[:,j]),q[:,j-1],q[:,j])
    q=np.where(np.isnan(q),np.nanmedian(q,0)[None],q); q[:,:6]=np.maximum.accumulate(q[:,:6],axis=1); XA.append(gaussian_filter(median_filter(q,(5,1),mode='nearest'),(2.0,0.4),mode='nearest'))
MC=51; QA=[]
for sd_,XS in zip((-1,1),XA):
  Qh=[]
  for i,zq in enumerate(zr):
      QX=(0,.03,.06,.09,.12,.145,.165,.18,.192) if zq>-0.075 else (0,.03,.06,.09,.12,.145,.165)
      kb=float(ss(0.055,0.13,-zq)); yy_=[(1-kb)*smp(g0,sd_*q,zq)+kb*0.5*(smp(GB,q,zq)+smp(GB,-q,zq)) if kb>0 else smp(g0,sd_*q,zq) for q in QX]
      pt=[(q,w) for q,w in zip(QX,yy_)]+[(XS[i,j],yl[j]) for j in range(len(yl)) if yl[j]>yy_[-1]+0.014]+[(XS[i,-1]-0.008,0.034)]
      pt=np.array(pt); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pt,axis=0),axis=1))]; from scipy.interpolate import PchipInterpolator as PC_
      c=PC_(L,pt,axis=0)(np.linspace(0,L[-1],300)); L2=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; q=np.linspace(0,L2[-1],MC); Qh.append(np.c_[np.interp(q,L2,c[:,0]),np.interp(q,L2,c[:,1])])
  QA.append(np.array(Qh))
Qr=np.stack([np.concatenate([(-1 if k==0 else 1)*QA[0][:,:0:-1,k],QA[1][:,:,k]],1) for k in (0,1)],-1); Qr[:,MC-1]=0.5*(QA[0][:,0]+QA[1][:,0])
Qs=np.stack([gaussian_filter(Qr[...,k],(1.6,1.6),mode='nearest') for k in (0,1)],-1); wt_=(1-ss(1,15,np.arange(len(zr))))[:,None,None]; Qs=Qs*(1-wt_)+np.stack([gaussian_filter(Qr[...,k],(0,1.0),mode='nearest') for k in (0,1)],-1)*wt_
# Ansatz exakt auf die alte Fläche legen (oben und an den Flanken), damit keine Stufe entsteht
bt=bm.copy(); bt.verts.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bt.faces.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bt,geom=[bt.faces[i] for i,f in enumerate(bm.faces) if any(lab.get(v)=='S' for v in f.verts)],context='FACES')
bT=BVHTree.FromBMesh(bt); from mathutils.kdtree import KDTree
on=[v for v in bm.verts if lab.get(v)!='S' and v in nv and nv[v].length>0 and -0.42<v.co.z<0.02]; kO=KDTree(len(on))
for i,v in enumerate(on): kO.insert(v.co,i)
kO.balance(); oN=[nv[v].normalized() for v in on]; onor={}
def alt_n(p):
    a=Vector((0,0,0))
    for c,i,d in kO.find_n(p,4): a+=oN[i]/(d+1e-4)
    return a.normalized()
nx=Qs.shape[1]
for i,zq in enumerate(zr):
    for j in range(nx):
        x,y=Qs[i,j]; wt=float(1-ss(0,12,i)); ws=float(ss(-0.002,0.014,y)); w=max(wt,ws)
        if w<=0: continue
        p=Vector((x,y,zq)); h=bT.find_nearest(p,0.02)
        if h[0] is None: continue
        q=Vector((h[0].x,h[0].y)); 
        for _ in range(3):   # auf gleicher Höhe bleiben
            h2=bT.find_nearest(Vector((q.x,q.y,zq)),0.02)
            if h2[0] is None: break
            q=Vector((h2[0].x,h2[0].y))
        e=0.0012*float(ss(0.012,0.024,y)); m=alt_n(Vector((q.x,q.y,zq))); q2=Vector((q.x-m.x*e,q.y-m.y*e))
        Qs[i,j]=(x+(q2.x-x)*w,y+(q2.y-y)*w); onor[(i,j)]=(w,m)
_Qg=np.stack([gaussian_filter(Qs[...,k],(3.0,2.2),mode='nearest') for k in (0,1)],-1); _wq=(ss(0,4,np.arange(len(zr)))*(1-ss(16,24,np.arange(len(zr)))))[:,None,None]*(1-ss(-0.01,0.008,Qs[...,1]))[...,None]; Qs=Qs*(1-_wq)+_Qg*_wq   # Kerben an der Armfalte glätten
def bT_pts(p):
    h=bT.find_nearest(p,0.02); return h[0].copy() if h[0] is not None else p
gs=[f for f in bm.faces if not any(lab.get(v)=='S' for v in f.verts) and abs(f.calc_center_median().x)<0.27 and f.calc_center_median().y<0.05]
gs=gs+list({e for f in gs for e in f.edges})+list({v for f in gs for v in f.verts})
cu=bmesh.ops.bisect_plane(bm,geom=gs,dist=1e-6,plane_co=(0,0,zr[0]),plane_no=(0,0,1))
for v in cu['geom_cut']:
    if isinstance(v,bmesh.types.BMVert): lab[v]='T'; nv[v]=alt_n(v.co)
cv_=[v for v in cu['geom_cut'] if isinstance(v,bmesh.types.BMVert)]
lim=lambda y,z,k=1: float(np.interp(y,yl,[np.interp(-z,-zr,XA[k][:,j]) for j in range(len(yl))]))
def innen(v):
    x,y,z=v.co
    if lab.get(v)=='S' or z>zr[0]+1e-5 or y>0.012: return False
    q=abs(x)-lim(max(y,-0.10),z,int(x>0)); n=nv.get(v)
    if q>0.007: return False
    return q<-0.004 or (n is not None and n.length>0 and n.normalized().x*(1 if x>0 else -1)>0.25)
kl=[f for f in bm.faces if f.calc_center_median().z>ZH-0.02 and all(innen(v) for v in f.verts)]; print('alte Bauchfläche gelöscht',len(kl)); bmesh.ops.delete(bm,geom=kl,context='FACES')
from scipy.spatial import cKDTree
Pg=np.dstack([Qs[...,0],Qs[...,1],np.repeat(zr[:,None],Qs.shape[1],1)]); Ng=np.cross(np.gradient(Pg,axis=0),np.gradient(Pg,axis=1)); Ng/=np.linalg.norm(Ng,axis=2,keepdims=True)
if Ng[30,50,1]>0: Ng=-Ng
kd=cKDTree(Pg.reshape(-1,3)); Ngf=Ng.reshape(-1,3); Pgf=Pg.reshape(-1,3)
for v in bm.verts:   # stehen gebliebener Rand der alten Fläche verschwindet unter der neuen
    if lab.get(v)=='S' or not (-0.39<v.co.z<-0.046) or v.co.y>0.040 or not v.link_faces: continue
    c=np.array(v.co); d,i=kd.query(c)
    if d>0.03: continue
    n=nv.get(v); sd=(c-Pgf[i])@Ngf[i]
    if n is None or n.length==0 or np.array(n.normalized())@Ngf[i]<0.35 or sd>0.012: continue
    w=float(ss(0.047,0.058,-c[2])*(1-ss(0.012,0.026,c[1])))
    if sd>-0.004: v.co=Vector(c-Ngf[i]*(sd+0.004)*w)
steg=[]
for f in bm.faces:   # Stege zwischen Ärmel und Körper sowie Fetzen außerhalb der neuen Flanke
    c=f.calc_center_median(); ls_={lab.get(v) for v in f.verts}
    if not (-0.375<c.z<-0.12) or not 0.20<abs(c.x)<0.275 or c.y>0.03: continue
    qv=[abs(v.co.x)-lim(v.co.y,v.co.z,int(v.co.x>0)) for v in f.verts]
    if c.y<0.012 and min(qv)<0.0045: steg.append(f)
print('Stege entfernt',len(steg)); bmesh.ops.delete(bm,geom=steg,context='FACES')
def randglatt(it=40):   # ausgefranste Schnittkanten zu ruhigen Linien ziehen
    r=[e for e in bm.edges if e.is_boundary and all(0.20<abs(v.co.x)<0.285 and -0.38<v.co.z<-0.08 and v.co.y<0.10 for v in e.verts)]
    G={}; P={}
    for e in r:
        a,b=(tuple(round(q,5) for q in v.co) for v in e.verts)
        if a!=b: P.setdefault(a,set()).add(b); P.setdefault(b,set()).add(a)
    # echte Ränder: Kanten, die auch nach Verschweißen nur einmal vorkommen
    cn={}
    for e in bm.edges:
        if e.is_boundary:
            k=frozenset(tuple(round(q,5) for q in v.co) for v in e.verts); cn[k]=cn.get(k,0)+1
    N={a:[b for b in bs if cn.get(frozenset((a,b)),0)==1] for a,bs in P.items()}; N={a:b for a,b in N.items() if len(b)==2}
    C={a:np.array(a) for a in P}
    for _ in range(it):
        D_={a:0.5*C[a]+0.25*(C[b[0]]+C[b[1]]) for a,b in N.items()}; C.update(D_)
    for v in bm.verts:
        k=tuple(round(q,5) for q in v.co)
        if k in N and lab.get(v)!='neu': v.co=Vector(C[k])
    print('Randpunkte geglättet',len(N))
rest=[]
for f in bm.faces:   # Reste der alten Fläche knapp über oder unter der neuen
    c=np.array(f.calc_center_median())
    if not (-0.395<c[2]<-0.075) or c[1]>-0.015 or any(lab.get(v)=='S' for v in f.verts): continue
    d,i=kd.query(c); sd=(c-Pgf[i])@Ngf[i]
    if d<0.045 and (sd<0.001 or (abs(c[0])<0.218 and sd<0.03)): rest.append(f)
print('Reste entfernt',len(rest)); bmesh.ops.delete(bm,geom=rest,context='FACES'); randglatt()
ovr={}
for v in bm.verts:   # Schattierung an der Ansatzlinie: Normalen der ungestörten Fläche behalten
    if lab.get(v)!='S' and v.link_faces and -0.09<v.co.z<-0.015 and v.co.y<-0.02 and v in nv and nv[v].length>0: ovr[v]=nv[v].normalized()
uvl=bm.loops.layers.uv.active; nr,nc=Qs.shape[:2]; gv=[[bm.verts.new((Qs[i,j,0],Qs[i,j,1],zr[i])) for j in range(nc)] for i in range(nr)]
# Lasche: oberste Reihe läuft 6 mm unter der alten Fläche weiter, damit an der Naht nichts durchblitzt
lsch=[]
for j in range(nc):
    m=onor[(0,j)][1] if (0,j) in onor else Vector((0,-1,0)); p=Vector((Qs[0,j,0],Qs[0,j,1],zr[0]+0.006)); h=bT_pts(p); lsch.append(bm.verts.new(h-m*0.0010))
su=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Qs[nr//2],axis=0),axis=1))]; su/=su[-1]; BR=(0.006,0.708,0.804,0.814); sm0=bm.faces[:][0].smooth if len(bm.faces) else True
for i in range(nr-1):
    for j in range(nc-1):
        f=bm.faces.new((gv[i][j],gv[i+1][j],gv[i+1][j+1],gv[i][j+1])); f.smooth=True
        for l,(a,b) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uvl].uv=(BR[0]+(BR[2]-BR[0])*su[b],BR[3]-(BR[3]-BR[1])*a/(nr-1))
for j in range(nc-1):
    f=bm.faces.new((lsch[j],gv[0][j],gv[0][j+1],lsch[j+1])); f.smooth=True
    for l,b in zip(f.loops,(j,j,j+1,j+1)): l[uvl].uv=(BR[0]+(BR[2]-BR[0])*su[b],BR[3]-(BR[3]-BR[1])*0.5/(nr-1))
P3_=np.dstack([Qs[...,0],Qs[...,1],np.repeat(zr[:,None],nc,1)]); Nq=np.cross(np.gradient(P3_,axis=0),np.gradient(P3_,axis=1)); Nq/=np.linalg.norm(Nq,axis=2,keepdims=True)
if Nq[nr//2,nc//2,1]>0: Nq=-Nq
bm.verts.index_update(); bm.faces.ensure_lookup_table(); f0=bm.faces[-1]; bm.normal_update()
if gv[nr//2][nc//2].normal.y>0: [f.normal_flip() for v in {f for r in gv for v in r for f in v.link_faces} for f in (v,)]
for j in range(nc): lab[lsch[j]]='T'; m=onor[(0,j)][1] if (0,j) in onor else Vector((0,-1,0)); nv[lsch[j]]=m; ovr[lsch[j]]=m
for i in range(nr):
    for j in range(nc):
        lab[gv[i][j]]='T'; nv[gv[i][j]]=Vector(Nq[i,j])
        if (i,j) in onor: w,m=onor[(i,j)]; ovr[gv[i][j]]=(m*w+Vector(Nq[i,j])*(1-w)).normalized(); nv[gv[i][j]]=ovr[gv[i][j]]
for v in bm.verts:
    x,y,z=v.co; ax_=abs(x)
    if lab.get(v)=='S' or z<ZH+0.0005 or ax_>0.236: continue
    n=nv.get(v,Vector((0,0,0)))
    if n.length==0: continue
    n=n.normalized()
    if y<-0.03 and z<0.12:
        w2=float((1-ss(0.200,0.232,ax_))*(1-ss(0.06,0.12,z))*ss(ZH+0.004,ZH+0.03,z)*ss(0.1,0.5,-n.y)); v.co.y=y-w2*ffold(x,z)
    elif y>0 and n.y>0.1:
        w2=float((1-ss(0.225,0.236,ax_))*(1-ss(0.08,0.14,z))*ss(ZH+0.004,ZH+0.03,z)*ss(0.1,0.5,n.y)); v.co.y=y+w2*fback(x,z)
for v in bm.verts:   # tiefe Höhle unter der hinteren Achsel anheben (war ein schwarzes Loch)
    x,y,z=v.co; n=nv.get(v)
    if not (0.215<abs(x)<0.285 and -0.19<z<-0.04 and -0.02<y<0.05) or n is None or n.length==0: continue
    ny=n.normalized().y
    if ny<0.15: continue
    w=float(ss(0.215,0.228,abs(x))*(1-ss(0.258,0.285,abs(x)))*ss(-0.19,-0.145,z)*(1-ss(-0.075,-0.04,z))*ss(0.15,0.5,ny)); v.co.y=y+w*max(0.,0.066-y)*0.9
# Schulter: gerade Schräge mit kleinem Knick an der Armansatznaht (Katalog)
for v in bm.verts:
    x,y,z=v.co
    if z>0.20 and abs(x)>0.215: k=math.exp(-((abs(x)-0.310)/0.030)**2)*float(ss(0.20,0.27,z)); v.co.z=z+0.0040*k; v.co.x=x+math.copysign(0.0025*k,x)
def rdg(p,sh): c=0.5+0.5*math.cos(p); return c**sh
def fold(z,a,s):
    # große, schräg laufende Stauchfalten (zwei gegenläufige Scharen, Zickzack wie im Katalog), nach unten dichter
    p=0.4 if s>0 else 2.3; u=z+0.10*z*z*np.sign(z); w1=0.5+0.5*math.sin(a+0.6+p+16*z); 
    h1=rdg(2*math.pi*u/0.098+1.9*math.sin(a+p)+0.45*math.sin(2*a+p),1.8)-0.36
    h2=rdg(2*math.pi*u/0.086-2.1*math.sin(a-0.5+p)+0.4*math.sin(2*a-p)+1.4,1.8)-0.36
    k=0.60+0.40*math.sin(31*z+2.1*p+1.3*math.sin(a))   # unregelmäßige Faltentiefe
    out_=max(0.,math.cos(a)); return (w1*h1+(1-w1)*h2)*1.35*k*(1-0.35*out_)
for v in bm.verts:
    x,y,z=v.co; s=1 if x>0 else -1
    if z>0.10 or abs(x)<0.225 or lab.get(v)=='T': continue
    zz,C=ax[s]; cx,cy=np.interp(z,zz,C[:,0]),np.interp(z,zz,C[:,1]); a=math.atan2(y-cy,(x-cx)*s); n=nv.get(v,Vector((0,0,0)))
    if n.length==0: continue
    n=n.normalized(); w=float((1-ss(-0.06,0.08,z))*ss(0.235,0.262,abs(x))); inw=max(0.,-n.x*s)
    wfb=float(ss(0.10,0.60,n.y)); wf=float(ss(0.10,0.60,-n.y)); w2=float((1-ss(-0.01,0.03,z))*ss(0.232,0.250,abs(x)))
    h=AMP*fold(z,a,s)*w*(1-0.75*inw)*(1-max(wf,wfb))+1.35*w2*(wf*ffold(x,z)+wfb*fback(x,z))*float(ss(ZC+0.004,ZC+0.02,z))
    r=math.hypot(x-cx,y-cy); q=(z-ZC)     # Überhang über dem Bündchen, dann eingezogen
    bl=0.0175*math.exp(-((q-0.020)/0.016)**2)*(1-0.5*inw); tuck=float(1-ss(0,0.011,q))
    mv.append((v,n*(h+bl),(cx,cy),tuck))
secT={1:at('R',ZC,22),-1:at('L',ZC,22)}
for v,d,c,tk in mv: 
    v.co+=Vector((d.x,d.y,d.z*0.4))
    if tk>0:   # Kante läuft exakt in das Bündchen
        cc,rr=secT[1 if v.co.x>0 else -1]; dx,dy=v.co.x-cc[0],v.co.y-cc[1]; r=math.hypot(dx,dy); t=np.interp(math.atan2(dy,dx)%(2*math.pi),th,rr,period=2*math.pi)+0.0005
        k=(r*(1-tk)+t*tk)/r; v.co.x=cc[0]+dx*k; v.co.y=cc[1]+dy*k
# Ärmelkontur beruhigen: Knicke an den Silhouetten rund ziehen, Falten vorn/hinten bleiben
_vs=[v for v in bm.verts if abs(v.co.x)>0.20 and -0.40<v.co.z<0.20]; _va=np.array([v.co[:] for v in _vs]); _wr=list(range(len(_vs)))
def _wf(i):
    while _wr[i]!=i: _wr[i]=_wr[_wr[i]]; i=_wr[i]
    return i
from scipy.spatial import cKDTree as _KT
for i,j in _KT(_va).query_pairs(6e-5): _wr[_wf(i)]=_wf(j)   # zusammengehörige Punkte mit Toleranz, nicht gerundet
_vk={v:_wf(i) for i,v in enumerate(_vs)}; _g={}
for v in _vs:
    if lab.get(v)!='T' and abs(v.co.x)>0.225 and -0.375<v.co.z<0.16: _g.setdefault(_vk[v],[]).append(v)
_tk={_vk[v] for v in _vs if lab.get(v)=='T' or not(abs(v.co.x)>0.225 and -0.375<v.co.z<0.16)}; _g={k:q for k,q in _g.items() if k not in _tk}
_G=list(_g.values()); _i={v:i for i,g in enumerate(_G) for v in g}; _P=np.array([g[0].co[:] for g in _G]); _nb=[set() for _ in _G]; _rm=set()
for e in bm.edges:
    a,b=e.verts
    if a in _i and b in _i:
        if _i[a]!=_i[b]: _nb[_i[a]].add(_i[b]); _nb[_i[b]].add(_i[a])
    elif a in _i or b in _i: _rm.add(_i[a] if a in _i else _i[b])
_ny=np.array([abs(nv[g[0]].normalized().y) if g[0] in nv and nv[g[0]].length>0 else 0 for g in _G]); _w=(1-0.65*ss(0.35,0.85,_ny))*ss(ZC+0.012,ZC+0.04,_P[:,2])*(1-ss(0.10,0.16,_P[:,2]))
_a=np.array([i for i in range(len(_G)) if _w[i]>0.02 and i not in _rm and _nb[i]]); _I=np.concatenate([np.fromiter(_nb[i],int) for i in _a]); _n=np.array([len(_nb[i]) for i in _a]); _o=np.r_[0,np.cumsum(_n)[:-1]]
for _ in range(int(E('BT_KONTUR','25'))):
    for lam in (0.55,-0.45): _P[_a]+=(np.add.reduceat(_P[_I],_o,axis=0)/_n[:,None]-_P[_a])*(lam*_w[_a])[:,None]
for i in _a:
    for v in _G[i]: v.co=_P[i]
# Ellbogen- und Schulterecke örtlich stärker runden
def rund(sel,it,lam_=0.5,mu_=-0.53,fit=None):
    vs=[v for v in bm.verts if v.link_faces and sel(v)>0]; va=np.array([v.co[:] for v in vs]); r=list(range(len(vs)))
    def f(i):
        while r[i]!=i: r[i]=r[r[i]]; i=r[i]
        return i
    for i,j in _KT(va).query_pairs(6e-5): r[f(i)]=f(j)
    ids={}; 
    for i in range(len(vs)): ids.setdefault(f(i),[]).append(i)
    ks=list(ids); no={k:n for n,k in enumerate(ks)}; ix={vs[i]:no[k] for k,q in ids.items() for i in q}; P=np.array([va[ids[k][0]] for k in ks]); w=np.array([sel(vs[ids[k][0]]) for k in ks]); nb=[set() for _ in ks]; rm=set()
    for e in bm.edges:
        a,b=e.verts
        if a in ix and b in ix:
            if ix[a]!=ix[b]: nb[ix[a]].add(ix[b]); nb[ix[b]].add(ix[a])
        elif a in ix or b in ix: rm.add(ix[a] if a in ix else ix[b])
    ac=[i for i in range(len(ks)) if i not in rm and nb[i]]; NB_=[np.array(list(nb[i])) for i in ac]; ac=np.array(ac)
    if fit is not None: P[ac]+=fit(P[ac])
    for _ in range(it):
        for q_ in (lam_,mu_): m=np.array([P[q].mean(0) for q in NB_]); P[ac]+=(m-P[ac])*(q_*w[ac])[:,None]
    for k,n in no.items():
        for i in ids[k]: vs[i].co=P[n]
    print('gerundet',len(ac))
rund(lambda v: float(ss(0.345,0.375,abs(v.co.x))*math.exp(-((v.co.z+0.105)/0.055)**2)) if abs(v.co.x)>0.345 and -0.24<v.co.z<0.03 else 0,45,mu_=-0.30)
for _ in range(1): rund(lambda v: math.exp(-((abs(v.co.x)-0.335)/0.016)**2-((v.co.z+0.050)/0.022)**2) if v.co.y<0.0 and 0.29<abs(v.co.x)<0.38 and -0.11<v.co.z<0.01 else 0,14)   # Stufe in der Ellbogenfalte
PC=PchipInterpolator; _sz=[.14,.16,.18,.20,.22,.24,.26,.28,.30,.32,.34,.36]; _si=[.368,.3645,.360,.3555,.350,.3445,.337,.3285,.318,.305,.276,.236]; _sk=[.368,.3645,.3595,.354,.3475,.340,.332,.323,.3115,.2935,.2585,.224]
def _schulter(P):   # Schulterkontur auf die gemessene Katalogkontur ziehen
    a=np.abs(P[:,0]); c=PC(_sz,_si)(np.clip(P[:,2],.14,.36)); t=PC(_sz,_sk)(np.clip(P[:,2],.14,.36)); w=ss(0.168,0.235,a)*(1-ss(0.345,0.385,P[:,2])); D=np.zeros_like(P); D[:,0]=np.sign(P[:,0])*np.minimum(a,c)*(t/c-1)*w; return D
rund(lambda v: float(ss(0.185,0.235,abs(v.co.x))*ss(0.13,0.18,v.co.z)) if abs(v.co.x)>0.165 and v.co.z>0.13 else 0,18,fit=_schulter)
# Wülste der Außenkontur aus dem Katalogfoto (Hochpass der gemessenen Silhouette), rundum an der Ärmelaußenseite
from PIL import Image as _Im
_fm=np.array(_Im.open(D+'front_rgba.png').split()[-1])>127
def _kontur(s):
    ys=np.arange(420,790); c=np.array([(np.where(_fm[y])[0][-1 if s>0 else 0]-532)/938 for y in ys])*s; c=gaussian_filter1d(c,4); hp=c-gaussian_filter1d(c,48,mode='nearest'); z=(489-ys)/915-0.007; return z[::-1],hp[::-1]
_KO={s:_kontur(s) for s in (-1,1)}; print('Wülste',[(round(float(h.min()*1000),1),round(float(h.max()*1000),1)) for _,h in _KO.values()])
def _wulst(P):
    D_=np.zeros_like(P); a=np.abs(P[:,0]); w=ss(0.315,0.372,a)*ss(-0.335,-0.315,P[:,2])*(1-ss(-0.045,-0.01,P[:,2]))
    for s in (-1,1): m=P[:,0]*s>0; D_[m,0]=s*WU*w[m]*np.interp(P[m,2]+0.10*P[m,1],*_KO[s])
    return D_
WU=float(os.environ.get('BT_WULST','1.0')); rund(lambda v: float(ss(0.31,0.35,abs(v.co.x))) if abs(v.co.x)>0.30 and -0.345<v.co.z<0.0 else 0,2,fit=_wulst)
print('Ärmelkontur geglättet',len(_a))
# Rumpf: weicher Überhang über dem Bund, an der Kante eingezogen
cR,rR=at('rumpf',ZH,14)
for v in bm.verts:
    x,y,z=v.co
    if z>-0.30 or z<ZH-1e-4 or lab.get(v)=='S': continue
    a=math.atan2(y-cR[1],x-cR[0]); r=math.hypot(x-cR[0],y-cR[1]); rr=np.interp(a%(2*math.pi),th,rR,period=2*math.pi)
    if r<rr-0.03 or r>rr+0.020: continue
    q=z-ZH; tk=float(1-ss(0,0.020,q)); r2=(r+0.0030*math.exp(-((q-0.026)/0.018)**2))*(1-tk)+(rr-0.0058)*tk; v.co.x=cR[0]+math.cos(a)*r2; v.co.y=cR[1]+math.sin(a)*r2
# --- Kängurutasche als eigene aufgenähte Lage (3 mm), Umriss wie comp_hoodie.py in Katalogpixeln
bv=BVHTree.FromBMesh(bm)
def bz(p0,c,p1,n=60): t=np.linspace(0,1,n)[:,None]; return (1-t)**2*np.array(p0)+2*(1-t)*t*np.array(c)+t**2*np.array(p1)
oL,oR=bz((396,611),(366,680),(337,755)),bz((688,611),(714,680),(741,762)); iL,iR=bz((421,613),(405,690),(352,790)),bz((660,613),(678,690),(731,798))
zpx=lambda py:(489-py)/915-0.007; xpx=lambda px:(px-532)/938
pyb=489-915*(ZH+0.004+0.007); tr=np.r_[0,0,np.linspace(0.006,1,60)]; NC_=92; e_=np.r_[0.004,0.010,0.018]; tc=np.r_[0,0,e_,np.linspace(0.028,0.972,NC_-10),1-e_[::-1],1,1]
PK=np.zeros((len(tr),len(tc),3)); YB=np.zeros(PK.shape[:2])
for i,t in enumerate(tr):
    py=611+t*(pyb-611); xl=np.interp(py,oL[:,1],oL[:,0]); xr=np.interp(py,oR[:,1],oR[:,0])
    for j,c in enumerate(tc):
        x=xpx(xl+(xr-xl)*c); z=zpx(py); h=bv.ray_cast(Vector((x,-1,z)),Vector((0,1,0))); YB[i,j]=h[0].y if h[0] else np.nan; PK[i,j]=(x,0,z)
YB=np.where(np.isnan(YB),np.nanmax(YB),YB); YS=gaussian_filter(YB,(1.2,1.2),mode='nearest')
for i,t in enumerate(tr):
    py=611+t*(pyb-611); xl=np.interp(py,oL[:,1],oL[:,0]); xr=np.interp(py,oR[:,1],oR[:,0])
    for j,c in enumerate(tc):
        px_=xl+(xr-xl)*c; de=min(px_-xl,xr-px_); d_=min(de,py-611)*1.07   # mm
        op=float(1-ss(735,770,py))*float(ss(611,640,py)); h=0.0012+0.0013*float(ss(0,4,d_))+op*0.0026*float(1-ss(4,24,de*1.07))
        ds=min(abs(px_-np.interp(py,iL[:,1],iL[:,0])),abs(px_-np.interp(py,iR[:,1],iR[:,0]))); h-=0.0013*math.exp(-(ds/3.2)**2)+0.0009*math.exp(-((py-614.5)/2.0)**2)
        if i==0 or j==0 or j==len(tc)-1: h=-0.0030
        h*=float(0.35+0.65*ss(pyb,pyb-14,py)) if h>0 else 1
        PK[i,j,1]=min(YS[i,j],YB[i,j]+0.0004)-h
print('Taschenlage',PK.shape,'y %.3f..%.3f'%(PK[...,1].min(),PK[...,1].max()))
def haarfuell():
    global _wr
    # fehlende Dreiecke in den Ärmeln füllen (kleine geschlossene Randschleifen)
    _vs=[v for v in bm.verts if abs(v.co.x)>0.24 and -0.375<v.co.z<0.30 and v.link_faces]; _va=np.array([v.co[:] for v in _vs]); _wr=list(range(len(_vs)))
    for i,j in _KT(_va).query_pairs(6e-5): _wr[_wf(i)]=_wf(j)
    _id={v:_wf(i) for i,v in enumerate(_vs)}; _c={}
    for e in bm.edges:
        a,b=e.verts
        if a in _id and b in _id and _id[a]!=_id[b]:
            k=frozenset((_id[a],_id[b])); _c.setdefault(k,[0,e]); _c[k][0]+=len(e.link_faces)
    _ad={}
    for k,(n,e) in _c.items():
        if n==1:
            a,b=k; _ad.setdefault(a,[]).append(b); _ad.setdefault(b,[]).append(a)
    _ad={k:set(q) for k,q in _ad.items()}; _fl=0; from collections import deque
    while True:   # kürzester Kreis durch jede offene Kante, auch wenn sich zwei Löcher einen Punkt teilen
        e0=next(((a,b) for a,q in _ad.items() for b in q),None)
        if e0 is None: break
        a,b=e0; pr={a:None}; dq=deque([a])
        while dq and b not in pr:
            x=dq.popleft()
            for y in _ad.get(x,()):
                if y not in pr and not (x==a and y==b): pr[y]=x; dq.append(y)
        if b not in pr: _ad[a].discard(b); _ad[b].discard(a); continue
        lp=[b]
        while pr[lp[-1]] is not None: lp.append(pr[lp[-1]])
        for x,y in zip(lp,lp[1:]+lp[:1]): _ad[x].discard(y); _ad[y].discard(x)
        if not 3<=len(lp)<=12 or min(abs(_vs[q].co.x) for q in lp)<0.262: continue
        f0=_vs[lp[0]].link_faces[0]; u0=f0.loops[0][uvl].uv.copy(); m=sum((nv.get(_vs[q],Vector((0,0,0))).normalized() for q in lp),Vector((0,0,0)))
        nw=[bm.verts.new(_vs[q].co) for q in lp]
        for q,w in zip(lp,nw): lab[w]='S'; nv[w]=nv.get(_vs[q],m)
        ff=bm.faces.new(nw); ff.smooth=True; ff.material_index=f0.material_index; ff.normal_update()
        if ff.normal.dot(m)<0: ff.normal_flip()
        for l in ff.loops: l[uvl].uv=u0
        _fl+=1
    print('Haarlöcher gefüllt',_fl)
haarfuell()
# Ärmel und Schultern einmal gerundet unterteilen (PN-Dreiecke), damit die Kontur keine Ecken zeigt
def pn_teilen(lmin):
    vs=[v for v in bm.verts if v.link_faces and (abs(v.co.x)>0.215 or v.co.z>0.25) and v.co.z>-0.375 and lab.get(v)!='T']; va=np.array([v.co[:] for v in vs]); r=list(range(len(vs)))
    def f(i):
        while r[i]!=i: r[i]=r[r[i]]; i=r[i]
        return i
    for i,j in _KT(va).query_pairs(6e-5): r[f(i)]=f(j)
    g={v:f(i) for i,v in enumerate(vs)}; N={}
    for v,k in g.items(): v.co=vs[k].co
    for v,k in g.items():
        for p in v.link_faces: N[k]=N.get(k,Vector((0,0,0)))+p.normal*p.calc_area()
    N={k:q.normalized() for k,q in N.items()}; nb_={}
    for e in bm.edges:
        a,b=e.verts
        if a in g and b in g and g[a]!=g[b]: nb_.setdefault(g[a],set()).add(g[b]); nb_.setdefault(g[b],set()).add(g[a])
    N0=dict(N)
    for _ in range(2): N={k:(q+sum((N[j] for j in nb_.get(k,())),Vector((0,0,0)))/max(1,len(nb_.get(k,())))).normalized() for k,q in N.items()}
    cut_=snap_
    ed=[]; tg=[]; at_=[]; cn={}
    for e in bm.edges:
        a,b=e.verts
        if a in g and b in g: k=frozenset((g[a],g[b])); cn[k]=cn.get(k,0)+len(e.link_faces)
    for e in bm.edges:
        a,b=e.verts
        if a not in g or b not in g or (a in cut_ and b in cut_): continue
        A,B=(g[a],g[b]) if g[a]<g[b] else (g[b],g[a])
        if A==B or cn[frozenset((A,B))]!=2: continue   # offene Kanten nicht teilen
        P,Q=vs[A].co,vs[B].co; d=Q-P; mm=(P+Q)*0.5
        if mm.y<0.0 and abs(mm.x)<0.358 and -0.13<mm.z<0.03: continue   # tiefe Ellenbogenfalte unverändert lassen
        if d.length<lmin: continue
        o=(N[A]*d.dot(N[A])-N[B]*d.dot(N[B]))*(-1/8)*float(ss(0.70,0.92,N0[A].dot(N0[B]))); L=d.length*0.12
        if o.length>L: o=o*(L/o.length)
        ed.append(e); at_.append((a.co+b.co)*0.5); tg.append((P+Q)*0.5+o)
    n0=len(bm.verts); r_=bmesh.ops.subdivide_edges(bm,edges=ed,cuts=1,use_grid_fill=True); kd_=_KT(np.array([p[:] for p in at_])); m=0
    for v in {q for q in r_['geom_inner'] if isinstance(q,bmesh.types.BMVert)}:
        d,i=kd_.query(np.array(v.co))
        if d<2e-5: v.co=tg[i]; m+=1
    print('PN geteilt',len(ed),'neue Punkte',len(bm.verts)-n0,'gesetzt',m)
# Schnittkante der alten Fläche exakt auf die oberste Reihe der neuen legen (sonst wirft sie als Lippe einen Schatten)
_tp=np.array([gv[0][j].co[:] for j in range(nc)]); _dg=np.diff(_tp,axis=0); _nk=0; snap_=set()
for v in cv_:
    if not v.is_valid or not v.link_faces or v.co.y>0.045: continue
    c=np.array(v.co); t=np.clip(((c-_tp[:-1])*_dg).sum(1)/((_dg**2).sum(1)+1e-12),0,1); q=_tp[:-1]+_dg*t[:,None]; k=np.linalg.norm(q-c,axis=1).argmin()
    if np.linalg.norm(q[k]-c)<0.006: v.co=Vector(q[k]); _nk+=1; snap_.add(v)
print('Haarkante angelegt',_nk)
bm.normal_update(); bm.verts.index_update(); _ok={v.index:n.copy() for v,n in ovr.items() if v.is_valid}; _p0=np.array([v.co[:] for v in bm.verts])
pn_teilen(0.0055); bm.verts.ensure_lookup_table(); _p1=np.array([bm.verts[i].co[:] for i in range(len(_p0))]); print('Reihenfolge erhalten bis',np.abs(_p1-_p0).max()); ovr={bm.verts[i]:n for i,n in _ok.items()}; print('Randnormalen',len(ovr)); rund(lambda v: float(ss(0.250,0.268,abs(v.co.x))*ss(-0.345,-0.325,v.co.z)*(1 if v.co.y>0.01 or abs(v.co.x)>0.365 or not -0.14<v.co.z<0.04 else 0)) if abs(v.co.x)>0.25 and v.co.z>-0.345 else 0,5)
_no={v.index:n for v,n in ovr.items()}; lab={}; nv={v:v.normal.copy() for v in bm.verts}; haarfuell()
bm.verts.index_update(); R3=MI.to_3x3(); OV={v.index:(R3@n).normalized() for v,n in ovr.items() if v.is_valid}; bm.transform(MI); bm.to_mesh(me); bm.free()
# --- neue Rippenflächen
objs=[ob]; meta={}
def band(nm,z0,z1,rect,shr,sm,lift):
    NU=220 if nm=='rumpf' else 80; tt=np.linspace(0,2*np.pi,NU+1); cT,rT=at(nm,z0,sm); cB,rB=at(nm,max(z1,sec[nm][0].min()),sm)
    rows=[]; H=z0-z1; e=0.0075 if nm=='rumpf' else 0.0045
    pr=[(-0.014,-0.012),(-0.004,-0.004)]+[(t*H,0) for t in np.linspace(0.02,1-e/H,14)]+[(H-e*0.3,-e*0.3),(H,-e),(H-e*0.3,-e*1.8),(H-e*1.5,-e*2.2),(H-0.025,-e*2.4),(H-0.055,-e*2.6)]
    for (d,o) in pr:
        t=np.clip(d/H,0,1); c=cT*(1-t)+cB*t; r=np.interp(tt%(2*np.pi),th,rT*(1-t)+rB*t,period=2*np.pi); r=r-shr*(1-0.25*math.sin(math.pi*t))+o
        zz=z0-d+lift(tt,t); rows.append(np.c_[c[0]+np.cos(tt)*r,c[1]+np.sin(tt)*r,zz])
    Q=np.array(rows).transpose(1,0,2); Q[-1]=Q[0]; n,m=Q.shape[:2]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[0],axis=0),axis=1))]; per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[:,8],axis=0),axis=1))]
    u=rect[0]+(rect[2]-rect[0])*s/s[-1]; v=rect[1]+(rect[3]-rect[1])*per/per[-1]
    fc=[]; fu=[]
    for i in range(n-1):
        for j in range(m-1): fc.append((i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j)); fu.append([(u[j],v[i]),(u[j+1],v[i]),(u[j+1],v[i+1]),(u[j],v[i+1])])
    a,b,c_,d_=[Q.reshape(-1,3)[k] for k in fc[5]]; nrm=np.cross(b-a,d_-a); ce=np.array([*cT,0])
    if nrm[:2]@(a-ce)[:2]<0: fc=[f[::-1] for f in fc]; fu=[f[::-1] for f in fu]
    vs=(np.c_[Q.reshape(-1,3),np.ones(n*m)]@np.array(MI).T)[:,:3]; sm_=bpy.data.meshes.new(nm); sm_.from_pydata(vs.tolist(),[],fc)
    l=sm_.uv_layers.new(name=me.uv_layers.active.name); l.data.foreach_set('uv',np.array(fu,np.float32).ravel()); sm_.materials.append(ob.active_material)
    o_=bpy.data.objects.new(nm,sm_); o_.matrix_world=MW; bpy.context.scene.collection.objects.link(o_); objs.append(o_)
    sB=s[np.array([k for k,(d,_) in enumerate(pr) if d>=0][0])]; meta[nm+'_rect']=np.array(rect); meta[nm+'_len']=np.array([s[-1],per[-1],sB,s[-6]]); print('Band',nm,'Umfang %.3f Höhe %.3f'%(per[-1],H),'Flächen',len(fc))
def patch(Q,rect,nm):
    n,m=Q.shape[:2]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[:,m//2],axis=0),axis=1))]; p=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[n//2],axis=0),axis=1))]
    u=rect[0]+(rect[2]-rect[0])*s/s[-1]; v=rect[1]+(rect[3]-rect[1])*p/p[-1]; fc=[]; fu=[]
    for i in range(n-1):
        for j in range(m-1): fc.append((i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1)); fu.append([(u[i],v[j]),(u[i+1],v[j]),(u[i+1],v[j+1]),(u[i],v[j+1])])
    a,b,c=[Q.reshape(-1,3)[k] for k in fc[len(fc)//2][:3]]
    if np.cross(b-a,c-a)[1]>0: fc=[f[::-1] for f in fc]; fu=[f[::-1] for f in fu]
    vs=(np.c_[Q.reshape(-1,3),np.ones(n*m)]@np.array(MI).T)[:,:3]; q=bpy.data.meshes.new(nm); q.from_pydata(vs.tolist(),[],fc)
    l=q.uv_layers.new(name=me.uv_layers.active.name); l.data.foreach_set('uv',np.array(fu,np.float32).ravel()); q.materials.append(ob.active_material)
    o_=bpy.data.objects.new(nm,q); o_.matrix_world=MW; bpy.context.scene.collection.objects.link(o_); objs.append(o_)
patch(PK,(0.885,0.185,0.995,0.812),'tasche'); meta['tasche_rect']=np.array((0.885,0.185,0.995,0.812))
sag=lambda tt,t: 0.004*t*np.cos(2*tt)*1.0-0.002*t
band('rumpf',ZH+0.002,-0.488,(0.812,0.010,0.872,0.560),0.0046,14,sag)
for s,nm in ((1,'R'),(-1,'L')): band(nm,ZC+0.002,max(sec[nm][3]+0.004,-0.506),(0.885 if s>0 else 0.945,0.010,0.935 if s>0 else 0.995,0.170),-0.0018,22,lambda tt,t:-0.013*t*t*np.sin(tt))
np.savez(D+'trim.npz',**meta)
def weld(ms):
    acc={}; kk=lambda c:(round(c.x,5),round(c.y,5),round(c.z,5))
    for m in ms:
        m.update()
        for f_ in m.polygons:
            f_.use_smooth=True; n=f_.normal*f_.area
            for vi in f_.vertices: k_=kk(m.vertices[vi].co); acc[k_]=acc.get(k_,Vector((0,0,0)))+n
    global NA
    for m in ms:
        NA=[(acc[kk(v.co)].normalized() if kk(v.co) in acc and acc[kk(v.co)].length>0 else v.normal.copy()) for v in m.vertices]; m.normals_split_custom_set_from_vertices(NA)
weld([me]); me.update(); me.normals_split_custom_set_from_vertices([OV[v.index] if v.index in OV else NA[v.index] for v in me.vertices]); [weld([o.data]) for o in objs[1:]]
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active=ob; bpy.ops.object.join()
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB',use_selection=True); print('Rumpf/Ärmel fertig, Flächen',len(me.polygons))
# --- Kordeln, Ösen, Endstücke
bw=bmesh.new(); bw.from_mesh(ob.data); bw.transform(ob.matrix_world); bvh=BVHTree.FromBMesh(bw)
def ray(x,z):
    h=bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0))); return h[0],h[1]
fab=np.array([26,31,51])/255.   # Kordelfarbe Katalog
lin=np.where(fab<=0.04045,fab/12.92,((fab+0.055)/1.055)**2.4)
W=np.zeros((32,32,4),np.float32); yy,xx=np.mgrid[0:32,0:32]; br=0.5+0.5*np.where(xx<16,np.sin(2*np.pi*(yy+xx)/16),np.sin(2*np.pi*(yy-xx)/16)); W[...,:3]=(np.clip(fab/1.10*(0.90+0.16*br[...,None]),0,1)); W[...,3]=1
wi=bpy.data.images.new('kordel',32,32); wi.pixels=W.ravel().tolist(); wi.pack()
def mat(name,col,metal,rough,img=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    if img: t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=img; m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(*col,1)
    if metal<.5: b.inputs['Specular IOR Level'].default_value=0.0
    return m
mC=mat('Kordel',None,0,1,wi); mM=mat('Metall',(0.30,0.31,0.33),1.0,0.22); mD=mat('Loch',(0.004,0.005,0.010),0,1)
mS=mat('Kordelschatten',(0.0045,0.0065,0.0140),0,1)
parts=[]
def tube(P,R,mt,rep,caps=True,flat=1.0):
    P=np.array(P); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); Xa=np.array([1.,0,0]); M=14; Rr=np.full(n,R) if np.isscalar(R) else np.array(R)
    vs=[]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for i in range(n):
        a=Xa-T[i]*(Xa@T[i]); a/=np.linalg.norm(a); b=np.cross(T[i],a)
        for k in range(M): t=2*np.pi*k/M; vs.append(P[i]+a*math.cos(t)*Rr[i]+b*math.sin(t)*Rr[i]*flat)
    fc=[]; fu=[]
    for i in range(n-1):
        for k in range(M):
            k2=(k+1)%M; fc.append((i*M+k,i*M+k2,(i+1)*M+k2,(i+1)*M+k)); fu.append([(k/M*2,L[i]*rep),((k+1)/M*2,L[i]*rep),((k+1)/M*2,L[i+1]*rep),(k/M*2,L[i+1]*rep)])
    if caps: fc+= [tuple(range(M))[::-1],tuple(range((n-1)*M,n*M))]; fu+=[[(0,0)]*M]*2
    a,b,c=np.array(vs)[list(fc[0][:3])]
    if np.cross(b-a,c-a)@(a-P[0])<0: fc=[f[::-1] for f in fc]; fu=[f[::-1] for f in fu]
    m=bpy.data.meshes.new('k'); m.from_pydata([tuple(v) for v in vs],[],fc); l=m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([q for f in fu for q in f],np.float32).ravel()); m.materials.append(mt)
    for p in m.polygons: p.use_smooth=True
    o=bpy.data.objects.new('k',m); bpy.context.scene.collection.objects.link(o); parts.append(o)
Rk=0.0050; XE,ZE=0.0565,0.3385
for s in (-1,1):
    p,n=ray(s*XE,ZE); n=Vector((n.x,min(n.y,-0.5),n.z)).normalized(); print('Öse',s,[round(q,3) for q in p],'n',[round(q,2) for q in n])
    q=n.to_track_quat('Z','Y')
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0066,minor_radius=0.0021,major_segments=32,minor_segments=10,location=p+n*0.0008,rotation=q.to_euler()); o=bpy.context.active_object; o.scale=(1,1,.7); o.data.materials.append(mM); parts.append(o)
    bpy.ops.mesh.primitive_circle_add(vertices=24,radius=0.0060,fill_type='NGON',location=p+n*0.0009,rotation=q.to_euler()); o=bpy.context.active_object; o.data.materials.append(mD); parts.append(o)
    zs=np.linspace(ZE-0.010,0.022,56); xs=s*np.interp(zs,[0.022,0.15,0.27,0.31,ZE],[0.0455,0.0465,0.0480,0.0525,XE]); ys=np.array([ray(x,z)[0].y for x,z in zip(xs,zs)])-Rk*0.92
    from scipy.signal import savgol_filter
    for _ in range(4): ys=np.minimum(ys,np.convolve(np.pad(ys,3,mode='edge'),np.ones(7)/7,'valid'))
    ys=np.minimum(ys,gaussian_filter1d(ys,2,mode='nearest'))
    c0=np.array(p+n*0.0002); st=[c0+np.array(n)*-0.004,c0+np.array(n)*0.0025+np.array([0,0,-.0005]),np.array([s*(XE-.0006),(c0[1]+ys[0])/2-0.0022,ZE-0.0050])]
    Pt=np.vstack([st,np.c_[xs,ys,zs]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Pt,axis=0),axis=1))]
    from scipy.interpolate import PchipInterpolator
    Pt=PchipInterpolator(L,Pt,axis=0)(np.r_[np.linspace(0,L[3],10)[:-1],np.linspace(L[3],L[-1],50)]); Pt[2:-1]=gaussian_filter1d(Pt,1.0,axis=0,mode='nearest')[2:-1]
    tube(Pt,Rk,mC,115)
    _h=Pt[(Pt[:,2]>0.268)&(Pt[:,2]<0.312)]; tube(np.array(_h)+np.array([0,0.0062,0]),0.0036,mS,1)   # Spalt hinter der Kordel unter der Kapuzenkante
    e=Pt[-1]; tube([e+[0,0,.0035],e+[0,0,.0025],e,e+[0,0,-.024],e+[0,0,-.0255]],[.0030,.0036,.0033,.0030,.0022],mM,1)
    print('Kordel',s,'x %.3f -> %.3f'%(Pt[0,0],Pt[-1,0]),'y %.3f..%.3f'%(Pt[:,1].min(),Pt[:,1].max()))
for s in (-1,1):   # dunkler Zwickel in der Höhle zwischen Arm und Körper; hinten eine zweite, glatte Lage vor den alten Kanten
    mZ=mat('Zwickel',(0.0020,0.0030,0.0066),0,1); _b=next(n for n in mZ.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); _b.inputs['Emission Color'].default_value=(0.0006,0.0008,0.0016,1); _b.inputs['Emission Strength'].default_value=1.0; zu=-0.1885 if s<0 else -0.158
    for y0,xa,xb,dy in ((0.026,0.222,0.258,0.0),(0.0640,0.222,0.2575,-0.016)):
        V=[]; F=[]; nz=30
        for z in np.linspace(-0.02,zu if dy==0 else max(zu,-0.166),nz):
            for u in np.linspace(0,1,9):
                yk=y0-0.050*float(ss(0.120,0.166,-z))*(dy!=0)
                V.append((s*(xa+(xb-xa-0.010*float(1-ss(0.09,0.14,-z)))*u),yk+dy*u**3,z+0.008*math.sin(math.pi*u)*float(ss(0.11,-zu,-z))))
        for i in range(nz-1):
            for j in range(8): F.append((i*9+j,i*9+j+1,(i+1)*9+j+1,(i+1)*9+j)[::(1 if (y0<0.05)==(s>0) else -1)])
        m=bpy.data.meshes.new('zw'); m.from_pydata(V,[],F); m.uv_layers.new(name='UVMap'); m.materials.append(mZ); o=bpy.data.objects.new('zw',m); bpy.context.scene.collection.objects.link(o); parts.append(o)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active=parts[0]
for o in parts:
    for p in o.data.polygons: p.use_smooth=True
bpy.ops.export_scene.gltf(filepath=D+'cords.glb',export_format='GLB',use_selection=True); print('cords.glb',len(parts))
