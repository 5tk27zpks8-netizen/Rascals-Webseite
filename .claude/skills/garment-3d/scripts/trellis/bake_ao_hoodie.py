import bpy
import os; D='/tmp/claude-0/s/711765397658/scratchpad/hd'.rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('AO_SPP','24')); sc.cycles.device='CPU'
img=bpy.data.images.new('ao',1024,1024); 
mat=ob.active_material; nt=mat.node_tree
n=nt.nodes.new('ShaderNodeTexImage'); n.image=img; nt.nodes.active=n
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
sc.world=bpy.data.worlds.new('w')
bpy.ops.object.bake(type='AO', margin=8)
img.filepath_raw=D+'ao.png'; img.file_format='PNG'; img.save()
print('AO fertig')
