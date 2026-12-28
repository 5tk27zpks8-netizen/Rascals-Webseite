import bpy, math, mathutils, numpy as np
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
dg=bpy.context.evaluated_depsgraph_get()
me=ob.data
uvl=me.uv_layers.active.data
for name,ang,px,py in [('f4',4,265,116),('f5',5,235,110)]:
    R=mathutils.Matrix.Rotation(math.radians(45*ang),4,'Z')@mathutils.Matrix.Translation((0,-3,0.42))@mathutils.Euler((math.radians(82),0,0)).to_matrix().to_4x4()
    ps=1.25/700
    lx=(px-300)*ps; ly=(350-py)*ps
    o=R@mathutils.Vector((lx,ly,0)); d=(R.to_3x3()@mathutils.Vector((0,0,-1))).normalized()
    ok,loc,n,fi,_,_=bpy.context.scene.ray_cast(dg,o,d)
    f=me.polygons[fi]; uv=np.mean([uvl[l].uv[:] for l in f.loop_indices],0)
    print(name,ok,tuple(round(v,4) for v in loc),tuple(round(v,3) for v in n),'uv',uv.round(4), 'px', (uv*2048).astype(int))
