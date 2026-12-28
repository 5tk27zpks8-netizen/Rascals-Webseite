import bpy, math, mathutils
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
exec(open(D+'build.py').read().split("bpy.ops.export_scene")[0])
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.device='CPU'; sc.view_settings.view_transform='Standard'
sc.render.resolution_x=600; sc.render.resolution_y=400
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.9,0.92,1)
for n,(rot,e) in {'key':((50,0,-35),3.0),'fill':((60,0,145),2.2)}.items():
    L=bpy.data.lights.new(n,'SUN'); L.energy=e; o=bpy.data.objects.new(n,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=0.42
T=mathutils.Vector((0,0.01,0.42))
for i,a in enumerate((0,315,180)):
    r=math.radians(a); d=mathutils.Vector((math.sin(r),-math.cos(r),0.75)).normalized()
    cam.location=T+d*2; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=D+f'col30_{i}.png'; bpy.ops.render.render(write_still=True)
