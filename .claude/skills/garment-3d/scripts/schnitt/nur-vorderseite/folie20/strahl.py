import bpy,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
bpy.ops.wm.open_mainfile(filepath='scene.blend'); sc=bpy.context.scene; cam=sc.camera; dg=bpy.context.evaluated_depsgraph_get()
rx,ry=sc.render.resolution_x,sc.render.resolution_y; M=cam.matrix_world; fr=cam.data.view_frame(scene=sc); tr,br,bl,tl=fr
k=980/1.16/870
def hit(fx,fy):
    cx,cy=fx*.635+177.9,fy*.635+57; px=(cx-533)*k+840/2; py=(cy-(505+13-870*0.045*np.cos(np.radians(8))))*k+980/2; a,b=px/840,1-py/980
    p=bl+(br-bl)*a+(tl-bl)*b; o=M.translation; d=(M@p-o).normalized()
    if cam.data.type=='ORTHO': o=M@Vector((p.x,p.y,0)); d=M.to_3x3()@Vector((0,0,-1))
    r=sc.ray_cast(dg,o,d); return (r[4].name if r[0] else '-', r[2].dot(d) if r[0] else 0, r[1])
from collections import OrderedDict
Z={}
for nme,xs,ys in (('links',np.arange(492,520,1.5),np.arange(194,216,1.0)),('rechts',np.arange(604,650,1.5),np.arange(186,240,1.5))):
    print(nme)
    for y in ys:
        s=''
        for x in xs:
            h=hit(x,y); c=Z.setdefault((h[0],h[1]>0),chr(65+len(Z))); s+=c
        print('%6.1f '%y+s)
print({v:k for k,v in Z.items()})
