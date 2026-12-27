# Umgebungsverschattung (Achsel, Ärmel am Rumpf, Kragen, Bund) aus der Form in eine kleine Karte backen
import bpy,os
D=os.getcwd()+'/'; bpy.ops.wm.open_mainfile(filepath='scene.blend'); sc=bpy.context.scene; o=bpy.data.objects['stoff']; import netz as N
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.use_denoising=False; w=sc.world; w.light_settings.distance=0.25
im=bpy.data.images.new('ao',N.ATW//4,N.ATH//4,float_buffer=False); nt=o.data.materials[0].node_tree; t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; nt.nodes.active=t
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
bpy.ops.object.bake(type='AO',margin=6); im.filepath_raw=D+'ao.png'; im.file_format='PNG'; im.save(); print('AO fertig')
