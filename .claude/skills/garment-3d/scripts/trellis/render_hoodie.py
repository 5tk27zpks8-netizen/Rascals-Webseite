import bpy,sys,math
D=sys.argv[-2]; bpy.ops.wm.open_mainfile(filepath=D+'scene.blend'); sc=bpy.context.scene; sc.cycles.samples=64
sc.render.threads_mode='FIXED'; sc.render.threads=2
for i in sys.argv[-1].split(','):
    bpy.data.objects['piv'].rotation_euler=(0,0,math.radians(45*int(i))); sc.render.filepath=D+'ang'+i+'.png'; bpy.ops.render.render(write_still=True)
