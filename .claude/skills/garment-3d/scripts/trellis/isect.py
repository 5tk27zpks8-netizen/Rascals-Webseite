import bpy, bmesh, numpy as np
from mathutils.bvhtree import BVHTree
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
M=np.array(ob.matrix_world)
bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bm.faces.ensure_lookup_table()
bmesh.ops.triangulate(bm,faces=bm.faces); bm.faces.ensure_lookup_table()
t=BVHTree.FromBMesh(bm)
pr=t.overlap(t)
F=bm.faces
real=[(a,b) for a,b in pr if a<b and not (set(v.index for v in F[a].verts)&set(v.index for v in F[b].verts))]
print('self-intersections',len(real))
C=np.array([(M@np.r_[F[a].calc_center_median()[:],1])[:3] for a,b in real])
P=np.array([-0.302,-0.072,-0.298])
if len(C):
    d=np.linalg.norm(C-P,axis=1); print('near notch (<3cm)',(d<0.03).sum())
    import collections
    print(collections.Counter([tuple(np.round(c,1)) for c in C]).most_common(15))
np.save(D+'isect.npy',C)
uvl=bm.loops.layers.uv.active
def kind(f):
    u=np.mean([l[uvl].uv[0] for l in f.loops]); v=np.mean([l[uvl].uv[1] for l in f.loops])
    return 'wall' if (0.17<u<0.24 and v>0.94) else 'fab'
import collections
print(collections.Counter([kind(F[a])+'-'+kind(F[b]) for a,b in real]))
z=[ (M@np.r_[F[a].calc_center_median()[:],1])[2] for a,b in real]; print('z range',min(z),max(z))
