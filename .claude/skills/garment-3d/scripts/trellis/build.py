import bpy, math, sys
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
img=[i for i in bpy.data.images if i.size[0]>0][0]
new=bpy.data.images.load(D+'tex_new.png'); img.user_remap(new)
mat=ob.active_material; nt=mat.node_tree
bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
hi=nt.nodes.new('ShaderNodeTexImage'); hi.image=bpy.data.images.load(D+'height.png'); hi.image.colorspace_settings.name='Non-Color'
bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=0.35; bu.inputs['Distance'].default_value=0.002
nt.links.new(hi.outputs['Color'],bu.inputs['Height'])
if bsdf.inputs['Normal'].is_linked:
    nt.links.new(bsdf.inputs['Normal'].links[0].from_socket,bu.inputs['Normal'])
nt.links.new(bu.outputs['Normal'],bsdf.inputs['Normal'])
bsdf.inputs['Roughness'].default_value=1.0
bsdf.inputs['Metallic'].default_value=0.0
bsdf.inputs['Specular IOR Level'].default_value=0.08
if 'Sheen Weight' in bsdf.inputs: bsdf.inputs['Sheen Weight'].default_value=0.3
bpy.ops.export_scene.gltf(filepath=D+'sweater_v2.glb', export_format='GLB', use_selection=False, export_image_format='JPEG', export_jpeg_quality=92)
# Kontrollbilder: 8 Winkel
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.cycles.device='CPU'; sc.view_settings.view_transform='Standard'
sc.render.resolution_x=600; sc.render.resolution_y=700
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.9,0.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
for n,(rot,e) in {'key':((50,0,-35),3.0),'fill':((60,0,145),2.2)}.items():
    L=bpy.data.lights.new(n,'SUN'); L.energy=e; L.angle=math.radians(20); o=bpy.data.objects.new(n,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.25
piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv); cam.parent=piv
cam.location=(0,-3,0.42); cam.rotation_euler=(math.radians(82),0,0)
for i in range(8):
    piv.rotation_euler=(0,0,math.radians(45*i))
    sc.render.filepath=D+f'ang{i}.png'; bpy.ops.render.render(write_still=True)
