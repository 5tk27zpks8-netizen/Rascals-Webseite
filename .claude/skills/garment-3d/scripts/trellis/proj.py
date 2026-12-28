# Projiziert das Katalogfoto (Vorderansicht) auf die Vorderseite der TRELLIS-Textur.
import bpy, numpy as np, sys
from PIL import Image
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=ob.data; me.calc_loop_triangles()
M=np.array(ob.matrix_world)
V=np.array([v.co for v in me.vertices]); V=(np.c_[V,np.ones(len(V))]@M.T)[:,:3]
T=np.array([t.vertices[:] for t in me.loop_triangles]); TL=np.array([t.loops[:] for t in me.loop_triangles])
uv=np.array([d.uv[:] for d in me.uv_layers.active.data])
img=[i for i in bpy.data.images if i.size[0]>0][0]; W,H=img.size
tex=np.array(img.pixels[:]).reshape(H,W,4)[::-1]  # Zeile 0 = oben
# Normalen
fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
# Vorderseite finden: Achse, deren Seite die meiste Druckfarbe zeigt -> Test beider Richtungen von Y
print('bbox', V.min(0).round(3), V.max(0).round(3))
np.save(D+'V.npy',V); np.save(D+'T.npy',T); np.save(D+'TL.npy',TL); np.save(D+'uv.npy',uv); np.save(D+'tex.npy',tex.astype(np.float32))
