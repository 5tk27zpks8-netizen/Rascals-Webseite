# Lokale Faltenglättung: schließt Falt-Taschen im Netz (statt Flicken). OV_LOCALFIX="x,y,z,r,iter;..."
import bpy,bmesh,os,numpy as np
from mathutils import Vector
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'
spec=os.environ.get('OV_LOCALFIX','')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
M=ob.matrix_world; Mi=M.inverted()
for s in [t for t in spec.split(';') if t.strip()]:
    x,y,z,r,it=[float(a) for a in s.split(',')]; c=Vector((x,y,z))
    P=np.array([(M@v.co)[:] for v in bm.verts]); d=np.linalg.norm(P-np.array(c[:]),axis=1)
    sel=np.where(d<r)[0]; w=np.clip(1-(d[sel]/r),0,1)**0.7
    vs=[bm.verts[i] for i in sel]
    for k in range(int(it)):
        new=[]
        for v,wi in zip(vs,w):
            nb=[e.other_vert(v).co for e in v.link_edges]
            if not nb: new.append(v.co.copy()); continue
            avg=sum(nb,Vector())/len(nb); new.append(v.co.lerp(avg,0.6*wi))
        for v,p in zip(vs,new): v.co=p
    print('Lokal geglättet',s,'Vertices',len(sel))
bm.to_mesh(me); bm.free(); me.update()
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
