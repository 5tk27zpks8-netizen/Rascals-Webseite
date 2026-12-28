import bpy,sys,math
bpy.ops.wm.open_mainfile(filepath='scene.blend')
s=bpy.context.scene; print([o.name for o in bpy.data.objects])
