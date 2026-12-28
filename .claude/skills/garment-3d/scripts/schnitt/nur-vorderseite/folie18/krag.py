import bpy,math,os
exec(open('bau.py').read().split("print('Dreiecke'")[0])
fa={'k':(.75,.45,.3,1)}
m=bpy.data.materials.new('kr'); m.use_nodes=True; b=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=fa['k']; b.inputs['Roughness'].default_value=1
kr=obj('krg',[gitter(kq,N.KUV,fl,True)],m); o=bpy.data.objects['stoff']
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.35,.35,1)
# Kragen aus dem Hauptnetz nehmen
import bmesh; V=[];F_=[];U=[];
bpy.data.objects.remove(o); o1=obj('stoff',aus[:-1],mA)
for nm,co in (('innen',(1,0,0,1)),('kante',(0,0,1,1))):
    m2=bpy.data.materials.new(nm+'x'); m2.use_nodes=True; next(q for q in m2.node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=co; bpy.data.objects[nm].data.materials[0]=m2
L=bpy.data.lights.new('s','SUN'); L.energy=3; lo=bpy.data.objects.new('s',L); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(40),0,math.radians(-30))
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; c.data.type='ORTHO'; c.data.ortho_scale=.16; sc.render.resolution_x=700; sc.render.resolution_y=700
from mathutils import Vector
s0=N.F['seam'][int(N.F['nf'])-1]; print('Ecke',s0)
for i,(rz,el) in enumerate(((45,10),(180,9),(0,9),(135,10),(60,50),(90,10))):
    a,e=math.radians(rz),math.radians(el); d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))); c.location=Vector(s0)+d*2; c.rotation_euler=(math.radians(90)-e,0,a); sc.render.filepath=os.getcwd()+'/kg%d.png'%i; bpy.ops.render.render(write_still=True)
