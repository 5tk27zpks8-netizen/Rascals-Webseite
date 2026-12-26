# Oversize: TRELLIS-Form übernehmen, Seitenverhältnis auf den Katalog bringen (B/H 0,85 statt 0,96), neu exportieren (Normalen über verschweißte Positionen gemittelt)
import bpy, bmesh, os
from mathutils import Vector, Matrix
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater_orig.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
SX,SZ=float(os.environ.get('OV_SX','0.931')),float(os.environ.get('OV_SZ','1.074'))
ob.data.transform(ob.matrix_world.inverted()@Matrix.Diagonal((SX,1.0,SZ,1.0))@ob.matrix_world)
bm=bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
# Delle hinten unten links (TRELLIS-Fehler, im Katalog glatt): Punkte in der Ellipse als Membran glätten, Rand fest
import numpy as np
bm.verts.ensure_lookup_table()
W=ob.matrix_world; key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5))
grp={}; [grp.setdefault(key(v),[]).append(v) for v in bm.verts]
G=list(grp.values()); gi={id(v):k for k,g in enumerate(G) for v in g}
Pw=np.array([(W@g[0].co)[:] for g in G])
nb=[set() for _ in G]
for e in bm.edges:
    a,b=gi[id(e.verts[0])],gi[id(e.verts[1])]
    if a!=b: nb[a].add(b); nb[b].add(a)
CX,CZ,RX,RZ=[float(x) for x in os.environ.get('OV_DENT','0.27,-0.22,0.09,0.12').split(',')]
r=((Pw[:,0]-CX)/RX)**2+((Pw[:,2]-CZ)/RZ)**2
reg=np.where((r<1)&(Pw[:,1]>-0.10))[0]; w=np.clip((1-r[reg])/0.35,0,1)   # weicher Rand
nbl=[np.array(sorted(nb[k])) for k in reg]
for it in range(int(os.environ.get('OV_DENT_IT','0'))):
    avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(reg,nbl)])
    Pw[reg]+=(avg-Pw[reg])*(0.5*w)[:,None]
Wi=W.inverted()
for k in reg:
    co=Wi@__import__('mathutils').Vector(Pw[k])
    for v in G[k]: v.co=co
print('Delle geglättet, Punkte',len(reg))
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)); acc={}
for f in bm.faces:
    for v in f.verts: acc[key(v)]=acc.get(key(v),Vector((0,0,0)))+f.normal*f.calc_area()
vn=[acc[key(v)].normalized()[:] for v in bm.verts]
bm.to_mesh(ob.data)
for p in ob.data.polygons: p.use_smooth=True
ob.data.normals_split_custom_set_from_vertices(vn)
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
print('sweater.glb', len(vn))
