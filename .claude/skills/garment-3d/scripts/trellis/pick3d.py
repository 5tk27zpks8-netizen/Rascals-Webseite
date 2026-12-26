import bpy,bmesh,math,os,sys
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.environ.get('GLB','sweater.glb'))
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world); bm.verts.ensure_lookup_table(); bm.normal_update(); bvh=BVHTree.FromBMesh(bm)
ang,px,py=[float(a) for a in os.environ['PICK'].split(',')]
W,H=840,980; S_=1.25
# Kamera: (0,-3,0.36), rot X 82°, um Pivot rotiert
R=Matrix.Rotation(math.radians(45*ang),4,'Z')
cr=Matrix.Rotation(math.radians(82),4,'X')
loc=R@Vector((0,-3,0.36)); rot=(R@cr).to_3x3()
right=rot@Vector((1,0,0)); up=rot@Vector((0,1,0)); fwd=rot@Vector((0,0,-1))
sx=(px-W/2)/max(W,H)*S_; sy=(H/2-py)/max(W,H)*S_
o=loc+right*sx+up*sy
h=bvh.ray_cast(o,fwd,10)
print('HIT',[round(c,3) for c in h[0]] if h[0] else None, 'n',[round(c,2) for c in h[1]] if h[1] else None)
if h[0]:
    from mathutils.interpolate import poly_3d_calc
    bm.faces.ensure_lookup_table(); f=bm.faces[h[2]]; uvl=bm.loops.layers.uv.active
    w=poly_3d_calc([l.vert.co for l in f.loops],h[0]); uv=sum((l[uvl].uv*w[i] for i,l in enumerate(f.loops)),Vector((0,0)))
    from PIL import Image; im=Image.open('tex_new.png'); W2,H2=im.size
    print('UV',round(uv.x,3),round(uv.y,3),'RGB',im.getpixel((int(uv.x*W2)%W2,int((1-uv.y)*H2)%H2)))
import numpy as np
V=np.array([v.co[:] for v in bm.verts]); O=np.array(o[:]); Fd=np.array(fwd[:])
t=(V-O)@Fd; d=np.linalg.norm((V-O)-t[:,None]*Fd[None],axis=1)
th=(np.array(h[0][:])-O)@Fd if h[0] else 99
m=(d<0.012)&(t<th-0.005)
print('Randpunkte vor dem Treffer',m.sum(), V[m].mean(0).round(3) if m.sum() else '', 'n-Mittel', np.array([bm.verts[i].normal[:] for i in np.where(m)[0]]).mean(0).round(2) if m.sum() else '')
