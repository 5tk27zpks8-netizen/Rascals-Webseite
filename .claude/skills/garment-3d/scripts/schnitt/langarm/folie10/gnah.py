# grau, nah: Kragen/Reißverschluss vorn, schräg, Seite, hinten; Bündchen
import bpy,sys,math,os
bpy.ops.wm.open_mainfile(filepath='scene.blend'); sc=bpy.context.scene; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.cycles.samples=24; sc.render.resolution_x=700; sc.render.resolution_y=700; c=bpy.data.objects['cam']; c.data.ortho_scale=.34
for q in sys.argv[-1].split(';'):
    n,w,x,z,e=q.split(',')[:5]; w,x,z,e=map(float,(w,x,z,e)); s=float(q.split(',')[5]) if q.count(',')>4 else .34; c.data.ortho_scale=s
    bpy.data.objects['piv'].rotation_euler=(0,0,math.radians(w)); c.location=(x,-3,z+3*math.tan(math.radians(e))); c.rotation_euler=(math.radians(90-e),0,0); sc.render.filepath=os.getcwd()+'/nz_'+n+'.png'; bpy.ops.render.render(write_still=True)
