# Pixel in greyang-Render -> Weltpunkt (Raycast); ANG und PX="x,y;x,y"
import bpy, math, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import bmesh
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.getcwd()+'/sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world); bvh=BVHTree.FromBMesh(bm)
for spec in os.environ['PICK'].split(';'):
    a,px,py=[float(x) for x in spec.split(',')]; th=math.radians(45*a)
    sc=1.25/490; hx=(px-210)*sc; vz=(245-py)*sc
    R=Matrix.Rotation(th,3,'Z'); cam=R@Vector((0,-3,0)); right=R@Vector((1,0,0)); fwd=R@Vector((0,1,0))
    o=cam+right*hx+Vector((0,0,vz)); h=bvh.ray_cast(o,fwd,10)
    print('PICK',spec,'->',tuple(round(c,3) for c in h[0]) if h[0] else None, 'n',tuple(round(c,2) for c in h[1]) if h[0] else '')
