# Hoodie: TRELLIS-Kordeln entfernen (zu dünn, ohne Metallteile), Ärmel-Knitter glätten,
# neue Kordeln als Röhren mit Metall-Endstücken und Ösen bauen (Lage aus Katalog und TRELLIS-Mittellinie)
import bpy, bmesh, numpy as np, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater_orig.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; MW=ob.matrix_world.copy()
bm=bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
W=lambda co: MW@co
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
# 1) Kordelflächen: liegen vor dem Körper (Strahl nach innen trifft gleich wieder Stoff)
bw=bm.copy(); bw.transform(MW); bvh=BVHTree.FromBMesh(bw); bw.faces.ensure_lookup_table()
kill=[]; pts={-1:[],1:[]}
for f in bw.faces:
    c=f.calc_center_median()
    if not (0.028<abs(c.x)<0.058) or c.z<-0.03 or c.z>0.335 or c.y>-0.05: continue
    if bvh.ray_cast(c+Vector((0,0.0015,0)),Vector((0,1,0)),0.035)[0] is not None:
        kill.append(f.index); pts[1 if c.x>0 else -1].append(c[:])
bmesh.ops.delete(bm,geom=[bm.faces[i] for i in kill],context='FACES')
lose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=lose,context='VERTS')
print('Kordelflächen entfernt',len(kill))
# 2) Ärmel und Flanken glätten (Taubin), UV-Nähte über Position verschweißt, Ränder fest
bm.verts.ensure_lookup_table()
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)); grp={}
for v in bm.verts: grp.setdefault(key(v),[]).append(v)
G=list(grp.values()); gid={v.index:i for i,g in enumerate(G) for v in g}
Pw=np.array([W(g[0].co)[:] for g in G]); ax=np.abs(Pw[:,0])
wgt=0.25+0.75*ss(0.22,0.30,ax)                      # Ärmel voll, Rumpf leicht
wgt*=1-ss(0.30,0.36,Pw[:,2])*(1-ss(0.18,0.24,ax))   # Kapuze/Hals unverändert
hb=ss(0.02,0.06,Pw[:,1])*ss(0.22,0.28,Pw[:,2])*(1-ss(0.17,0.23,ax)); wgt=np.maximum(wgt,0.9*hb)  # Kapuze hinten: TRELLIS-Querkante glätten
gnb=[set() for _ in G]; ec={}
for e in bm.edges:
    a,b=gid[e.verts[0].index],gid[e.verts[1].index]
    if a!=b:
        gnb[a].add(b); gnb[b].add(a); k=(min(a,b),max(a,b)); ec[k]=ec.get(k,0)+len(e.link_faces)
rand=set(i for k,c in ec.items() if c<2 for i in k)
act=np.array([i for i in range(len(G)) if i not in rand and wgt[i]>0.02])
NB=[np.array(list(gnb[i])) for i in act]; P=np.array([g[0].co[:] for g in G]); wa=wgt[act]
for it in range(int(os.environ.get('HD_IT','45'))):
    for lam in (0.5,-0.53):
        mean=np.array([P[nb].mean(0) for nb in NB]); P[act]=P[act]+(mean-P[act])*(lam*wa)[:,None]
for i in act:
    for v in G[i]: v.co=P[i]
print('geglättet',len(act),'Punkte')
# 2b) Kapuze hinten: unterer Rand rund (U) statt spitz (V) wie im Katalog – Rückenteil unter der Kapuze seitlich nach außen ziehen
MI=MW.inverted(); Pw=np.array([(MW@Vector(P[i]))[:] for i in range(len(G))])
nv=np.zeros((len(G),3))
for i,g in enumerate(G): nv[i]=(MW.to_3x3()@g[0].normal)[:]
xb=np.arange(-0.19,0.1901,0.01); zb=np.arange(0.20,0.46,0.005)
out=np.full((len(xb),len(zb)),np.nan)
bk=Pw[:,1]>0.05
for a_,x in enumerate(xb):
    mx=bk&(np.abs(Pw[:,0]-x)<0.012)
    for b_,z in enumerate(zb):
        k=mx&(np.abs(Pw[:,2]-z)<0.006)
        if k.any(): out[a_,b_]=Pw[k,1].max()
def fillnan(r):
    i=np.arange(len(r)); g=~np.isnan(r); return np.interp(i,i[g],r[g]) if g.any() else r
out=np.array([fillnan(r) for r in out])
from scipy.ndimage import maximum_filter1d
out=maximum_filter1d(out,5,axis=1)   # Lücken (nur innere Lage im Bin) überbrücken
yback=out[:,np.argmin(np.abs(zb-0.25))]
zold=np.zeros(len(xb)); yH=np.zeros(len(xb))
for a_ in range(len(xb)):
    d=out[a_]-yback[a_]; sel=(zb>0.27)&(zb<0.43); bm_=np.where(sel)[0][np.argmax(d[sel])]
    if d[bm_]<0.015: zold[a_]=np.nan; yH[a_]=np.nan; continue
    b_=bm_
    while b_>0 and d[b_-1]>=0.015: b_-=1
    zold[a_]=zb[b_]; yH[a_]=out[a_,min(len(zb)-1,b_+4)]
ok_=~np.isnan(zold)
ztip=np.nanmin(zold[np.abs(xb)<0.02])
znew=np.where(ok_,np.minimum(zold,ztip+0.055*(np.abs(xb)/0.17)**3),np.nan)
print('Kapuzenrand alt',np.round(zold[::3],3),'neu',np.round(znew[::3],3))
cnt=0; WH=float(os.environ.get('HD_HW','0.20'))
ic=np.argmin(np.abs(xb)); Dc=np.maximum(out[ic]-yback[ic],0)   # Kapuzendicke in der Mitte über die Höhe
for i in range(len(G)):
    x,y,z=Pw[i]
    if y<0.05 or nv[i,1]<0.25 or abs(x)>WH or z>0.46: continue
    ze=ztip+float(os.environ.get('HD_URISE','0.05'))*(abs(x)/WH)**float(os.environ.get('HD_UPOW','3'))   # U-förmiger Unterrand
    if z<ze-0.004: continue
    prof=(1-(x/WH)**2)**float(os.environ.get('HD_PE','0.3'))   # runder Querschnitt
    s_=np.clip((z-ze+0.004)/0.016,0,1); s_=np.sqrt(1-(1-s_)**2)
    yb=np.interp(x,xb,yback); yt=yb+(max(np.interp(float(os.environ.get('HD_DZ','0.36')),zb,Dc),0.045) if os.environ.get('HD_DCONST') else max(np.interp(min(max(z,ztip+0.03),0.38),zb,Dc),0.045))*prof*s_   # Kapuzenrand als dicker Wulst
    wtop=1-ss(0.38,0.46,z)
    dy=(yt-y)*wtop
    if dy>0.0005:
        w_=MI@Vector((x,y+dy,z))
        for v in G[i]: v.co=w_
        P[i]=w_[:]; cnt+=1
print('Kapuze ausgeformt',cnt,'Punkte')
# kurz nachglätten
reg=np.array([i for i in act if Pw[i,1]>0.05 and abs(Pw[i,0])<0.24 and 0.26<Pw[i,2]<0.50])
NB2=[np.array(list(gnb[i])) for i in reg]
for it in range(60):
    for lam in (0.5,-0.53):
        mean=np.array([P[nb].mean(0) for nb in NB2]); P[reg]=P[reg]+(mean-P[reg])*lam
for i in reg:
    for v in G[i]: v.co=P[i]
# Normalen neu: flächengewichtet, über verschweißte Positionen gemittelt (keine Kanten an UV-Nähten)
bm.normal_update(); bm.verts.ensure_lookup_table()
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)); gacc={}
for f in bm.faces:
    n=f.normal*f.calc_area()
    for v in f.verts: k=key(v); gacc[k]=gacc.get(k,Vector((0,0,0)))+n
vn=[]
for v in bm.verts:
    n=gacc.get(key(v),v.normal).normalized() if key(v) in gacc else v.normal
    vn.append(n[:])
bm.to_mesh(ob.data); ob.data.update()
for p in ob.data.polygons: p.use_smooth=True
ob.data.normals_split_custom_set_from_vertices(vn)
print('Normalen neu gesetzt',len(vn))
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB',use_selection=True)
# 3) neue Kordeln
bw=bmesh.new(); bw.from_mesh(ob.data); bw.transform(MW); bvh=BVHTree.FromBMesh(bw)
from PIL import Image
tx=np.array(Image.open(D+'tex_new.png').convert('RGB')).astype(np.float32)/255.; cov=np.load(D+'cov.npy')
fab=np.median(tx[cov],0); lin=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4); fl=lin(fab)
def mat(name,col,metal,rough):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    if metal<0.5: b.inputs['Specular IOR Level'].default_value=0.0  # Stoff: kein Spiegeln des hellen Hintergrunds
    return m
mC=mat('Kordel',tuple(fl*np.array([0.78,0.80,0.92])),0.0,1.0); mM=mat('Metall',(0.62,0.63,0.66),1.0,0.32)
R=0.0047; Z_TOP=0.335; Z_AG=0.023; Z_END=-0.003   # Ösen- und Endstückhöhe aus dem Katalogfoto (decal.json-Abbildung)
objs=[]
for s in (-1,1):
    Q=np.array(pts[s]); A=np.polyfit(Q[:,2],Q[:,0],1)   # Mittellinie x(z) der TRELLIS-Kordel
    zs=np.linspace(Z_TOP,Z_AG,40); xs=np.polyval(A,zs); ys=[]
    for x,z in zip(xs,zs):
        h=bvh.ray_cast(Vector((x,-1.0,z)),Vector((0,1,0)),2.0); ys.append(h[0].y if h[0] else -0.17)
    ys=np.array(ys)-R-0.0008
    # hängende Kordel überbrückt Mulden: untere Hülle in -y
    for _ in range(3): ys=np.minimum(ys,np.convolve(np.pad(ys,4,mode='edge'),np.ones(9)/9,'valid'))
    cu=bpy.data.curves.new('k%d'%s,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=R; cu.bevel_resolution=3; cu.use_fill_caps=True
    sp=cu.splines.new('POLY'); sp.points.add(len(zs)-1)
    for p,(x,y,z) in zip(sp.points,zip(xs,ys,zs)): p.co=(x,y,z,1)
    co=bpy.data.objects.new('Kordel%d'%s,cu); bpy.context.collection.objects.link(co); co.data.materials.append(mC); objs.append(co)
    # Metall-Endstück
    xa=np.polyval(A,(Z_AG+Z_END)/2); bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=R*1.2,depth=Z_AG-Z_END,location=(xa,ys[-1],(Z_AG+Z_END)/2))
    ag=bpy.context.active_object; ag.data.materials.append(mM); objs.append(ag)
    # Öse am Kapuzenrand
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0062,minor_radius=0.0016,major_segments=24,minor_segments=8,location=(xs[0],ys[0]+R*0.6,Z_TOP),rotation=(math.radians(90),0,0))
    oe=bpy.context.active_object; oe.data.materials.append(mM); objs.append(oe)
    print('Kordel',s,'x oben %.3f unten %.3f, y %.3f..%.3f'%(xs[0],xs[-1],ys.min(),ys.max()))
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.convert(target='MESH')
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.gltf(filepath=D+'cords.glb',export_format='GLB',use_selection=True)
print('cords.glb',len(objs),'Teile')
