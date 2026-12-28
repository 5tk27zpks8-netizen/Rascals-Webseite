import bpy, math, os
D=os.getcwd()+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.render.resolution_x=420; sc.render.resolution_y=490
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.9,0.92,1)
m=bpy.data.materials.new('g'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.25,0.3,0.45,1)
for o in bpy.data.objects:
    if o.type=='MESH': o.data.materials.clear(); o.data.materials.append(m)
L=bpy.data.lights.new('k','SUN'); L.energy=3; lo=bpy.data.objects.new('k',L); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(40),0,math.radians(20))
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.25
piv=bpy.data.objects.new('p',None); sc.collection.objects.link(piv); cam.parent=piv
cam.location=(0,-3,0.0); cam.rotation_euler=(math.radians(90),0,0)
for a in [int(x) for x in os.environ.get('ANGS','1,6').split(',')]:
    piv.rotation_euler=(0,0,math.radians(45*a)); sc.render.filepath=D+f'grey{a}.png'; bpy.ops.render.render(write_still=True)
