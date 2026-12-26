import os
import bpy, math, sys
D='/tmp/claude-0/s/711765397658/scratchpad/ov/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
img=[i for i in bpy.data.images if i.size[0]>0][0]
from PIL import Image as _I; _I.open(D+'tex_new.png').convert('RGB').save(D+'tex_new.jpg',quality=92)
new=bpy.data.images.load(D+'tex_new.jpg'); img.user_remap(new)
mat=ob.active_material; nt=mat.node_tree
import os as _os
if _os.path.exists(D+'cords.glb'):  # Kordeln, Metall-Endstücke, Ösen (smooth.py)
    bpy.ops.import_scene.gltf(filepath=D+'cords.glb'); print('Kordeln importiert')
bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
# Stoffrelief als echte Tangentenraum-Normalenkarte (h2n.py), damit glTF/three.js sie korrekt liest
hi=nt.nodes.new('ShaderNodeTexImage'); hi.image=bpy.data.images.load(D+'normal.jpg'); hi.image.colorspace_settings.name='Non-Color'
nm=nt.nodes.new('ShaderNodeNormalMap'); nm.space='TANGENT'; nm.uv_map=ob.data.uv_layers.active.name
nt.links.new(hi.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],bsdf.inputs['Normal'])
bsdf.inputs['Roughness'].default_value=1.0
bsdf.inputs['Metallic'].default_value=0.0
bsdf.inputs['Specular IOR Level'].default_value=float(os.environ.get('GARMENT_SPEC','0.08'))
if 'Sheen Weight' in bsdf.inputs: bsdf.inputs['Sheen Weight'].default_value=0.02  # mehr wirkte auf Navy wie Satin
# Druck vorn als eigenes, hauchdünn aufliegendes Decal mit hochaufgelöster Textur
import json, bmesh
J=json.load(open(D+'decal.json'))
for side,j in J.items():
    dm=bpy.data.materials.new('druck_'+side); dm.use_nodes=True; dnt=dm.node_tree
    db=next(n for n in dnt.nodes if n.type=='BSDF_PRINCIPLED')
    ti=dnt.nodes.new('ShaderNodeTexImage'); ti.image=bpy.data.images.load(D+'decal_'+side+'.png'); ti.extension='CLIP'
    dnt.links.new(ti.outputs['Color'],db.inputs['Base Color']); dnt.links.new(ti.outputs['Alpha'],db.inputs['Alpha'])
    db.inputs['Roughness'].default_value=0.8; db.inputs['Specular IOR Level'].default_value=0.12
    try: dm.surface_render_method='BLENDED'
    except Exception: pass
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); bm.normal_update()
    SG=j['SG']
    def P(co): return (j['cx']+(co.x*(-SG)-j['mx'])*j['bx'], j['cz']-(co.z-j['mz'])*j['bz'])
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    bvh=BVHTree.FromBMesh(bm); inward=Vector((0,-SG,0)); front_layer=0
    kill=[]
    for f in bm.faces:
        ps=[P(v.co) for v in f.verts]
        inside=any(j['x0']-3<=px<=j['x1']+3 and j['y0']-3<=py<=j['y1']+3 for px,py in ps)
        if not inside or f.normal.y*SG<float(os.environ.get('GARMENT_DECAL_NY','0.2')): kill.append(f); continue
        hit=bvh.ray_cast(f.calc_center_median()+inward*0.002,inward,0.05)
        if hit[0] is not None and hit[3]>0.012 and hit[1].y*SG>0.2: kill.append(f); front_layer+=1  # Fläche liegt vor dem Körper (z. B. Kordel)
    bmesh.ops.delete(bm,geom=kill,context='FACES')
    # nur zusammenhängende Hauptstücke behalten (keine Druckreste auf Falten neben der Schrift)
    seen=set(); comps=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; comp=[]; seen.add(f0.index)
        while st:
            f=st.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        comps.append(comp)
    if comps:
        ar=[sum(f.calc_area() for f in c) for c in comps]; amax=max(ar)
        drop=[f for c,a in zip(comps,ar) if a<amax*float(os.environ.get('OV_DECAL_KEEP','0.05')) for f in c]
        bmesh.ops.delete(bm,geom=drop,context='FACES'); print('Decal',side,'Teilstücke',len(comps),'entfernt',len(drop))
    for v in bm.verts: v.co=v.co+v.normal*0.0008
    uvl=bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops:
            px,py=P(l.vert.co); l[uvl].uv=((px-j['x0'])/(j['x1']-j['x0']), 1-(py-j['y0'])/(j['y1']-j['y0']))
    dme=bpy.data.meshes.new('druck_'+side); bm.to_mesh(dme); bm.free()
    for poly in dme.polygons: poly.use_smooth=True
    dme.materials.clear(); dme.materials.append(dm)
    do=bpy.data.objects.new('druck_'+side,dme); bpy.context.scene.collection.objects.link(do)
    print('Decal',side,len(dme.polygons),'Flächen, vorgelagert entfernt',front_layer)
bpy.ops.export_scene.gltf(filepath=D+'oversize-washed.glb', export_format='GLB', use_selection=False, export_image_format='AUTO')  # Stoff als JPEG, Decals als PNG mit Alpha
# Kontrollbilder: 8 Winkel
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=128; sc.cycles.use_denoising=True; sc.cycles.device='CPU'; sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=float(os.environ.get('GARMENT_EXPOSURE','0.15'))  # Katalog-Studio heller
sc.render.resolution_x=840; sc.render.resolution_y=980
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.9,0.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
# Hintergrund für die Kamera immer weiß, unabhängig von der Belichtung (Licht auf den Stoff bleibt unverändert)
_ex=sc.view_settings.exposure
if _ex<0.15:
    wn=w.node_tree.nodes; wl=w.node_tree.links; bg=wn['Background']; out=wn['World Output']
    bg2=wn.new('ShaderNodeBackground'); bg2.inputs[0].default_value=(0.9,0.9,0.92,1); bg2.inputs[1].default_value=2**(0.15-_ex)
    lp=wn.new('ShaderNodeLightPath'); mx=wn.new('ShaderNodeMixShader')
    wl.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); wl.new(bg.outputs[0],mx.inputs[1]); wl.new(bg2.outputs[0],mx.inputs[2]); wl.new(mx.outputs[0],out.inputs[0])
for n,(rot,e) in {'key':((50,0,-35),3.0),'fill':((60,0,145),2.2),'top':((35,0,-10),3.4)}.items():  # top: Studiolicht von oben vorn wie im Katalog
    L=bpy.data.lights.new(n,'SUN'); L.energy=e; L.angle=math.radians(20); o=bpy.data.objects.new(n,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.25
piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv); cam.parent=piv
if os.environ.get('GARMENT_LIGHT_FOLLOW')=='1':   # Studiolicht dreht mit der Kamera (wie im Shop): jede Ansicht wie im Katalog ausgeleuchtet
    for o in list(sc.objects):
        if o.type=='LIGHT': o.parent=piv
cam.location=(0,-3,0.36); cam.rotation_euler=(math.radians(82),0,0)
for i in ([int(x) for x in os.environ['GARMENT_ANGS'].split(',')] if os.environ.get('GARMENT_ANGS') else range(8)):
    piv.rotation_euler=(0,0,math.radians(45*i))
    sc.render.filepath=D+f'ang{i}.png'; bpy.ops.render.render(write_still=True)
