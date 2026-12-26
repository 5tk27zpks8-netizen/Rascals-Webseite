# Kapuze hinten: nur die äußere Stofflage (Strahltest) mit Taubin-Glättung beruhigen (Knautschfalten, Kasten-Ecken, Deckelstufe),
# Nachbarn nur innerhalb der Außenlage -> kein Reißen; Innenlage danach unter die neue Außenfläche legen.
import bpy,bmesh,os,numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'
E=lambda k,d: float(os.environ.get(k,d))
C=np.array([0,E('HT_CY','0.07'),E('HT_CZ','0.30')])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data; MW=ob.matrix_world.copy()
bm=bmesh.new(); bm.from_mesh(me); bm.transform(MW); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
bm.normal_update(); bm.verts.ensure_lookup_table()
P=np.array([v.co[:] for v in bm.verts]); N=np.array([v.normal[:] for v in bm.verts])
ss=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
w=ss(E('HT_Z0','0.24'),E('HT_Z1','0.32'),P[:,2])*ss(E('HT_Y0','-0.03'),E('HT_Y1','0.06'),P[:,1])*(1-ss(0.21,0.25,np.abs(P[:,0])))
reg=np.where(w>0)[0]
bvh=BVHTree.FromBMesh(bm)
U=P-C; U/=np.linalg.norm(U,axis=1,keepdims=True)+1e-9
outer=np.zeros(len(P),bool)
for i in reg:
    dv=Vector(U[i]); outer[i]=bvh.ray_cast(Vector(P[i])+dv*0.0015,dv,0.6)[0] is None
facing=(N*U).sum(1)>E('HT_DOT','-0.2')
movable=(outer|facing)&(w>0)
nb=[[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
nbo=[[k for k in n if movable[k] or not (w[k]>0)] for n in nb]   # Außenlage + fester Rand außerhalb der Region
X=P.copy(); idx=np.where(movable)[0]
lam,mu=E('HT_LAM','0.5'),E('HT_MU','-0.53')
for it in range(int(E('HT_IT','60'))):
    for f in (lam,mu):
        L=np.zeros_like(X)
        for i in idx:
            n=nbo[i]
            if n: L[i]=X[n].mean(0)-X[i]
        X[idx]+=f*w[idx,None]*L[idx]
dmax=np.linalg.norm(X-P,axis=1).max()
# Innenlage (nicht verschoben) unter die Außenfläche legen: Radius je Richtung <= Außenradius - Dicke
ro=np.linalg.norm(X[idx]-C,axis=1); tree=cKDTree(U[idx])
inn=np.where((w>0)&~movable)[0]; dd,j=tree.query(U[inn],k=6)
rlim=ro[j].min(1)-E('HT_TH','0.008'); ri=np.linalg.norm(X[inn]-C,axis=1)
fix=ri>rlim; X[inn[fix]]=C+U[inn[fix]]*rlim[fix,None]
print('Kapuze geglättet: Außenlage',len(idx),'max %.3f'%dmax,'Innenlage nach innen',int(fix.sum()))
for v,p in zip(bm.verts,X): v.co=Vector(p)
bm.transform(MW.inverted()); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=True
me.update(); acc={}
key=lambda c:(round(c.x,5),round(c.y,5),round(c.z,5))
for f in me.polygons:
    n=f.normal*f.area
    for vi in f.vertices: k=key(me.vertices[vi].co); acc[k]=acc.get(k,Vector((0,0,0)))+n
me.normals_split_custom_set_from_vertices([acc[key(v.co)].normalized() if acc[key(v.co)].length>0 else v.normal for v in me.vertices])
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
