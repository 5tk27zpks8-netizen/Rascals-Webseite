# Cap mit gebogenem Schirm (Folie 39): Netz aus cap_geo.npz, Texturen aus cap_tex.py -> GLB + 8 Winkel + Katalogansicht
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
NAME=os.environ.get('CAP_NAME','cap-gebogen-helm')
g=np.load(D+'cap_geo.npz'); P=g['crown']; BP=g['brim']
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene

def grid_mesh(name,Pts,U,V,close_top=False):
    nr,nc=Pts.shape[:2]; bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap')
    vs=[[bm.verts.new(Pts[i,j]) for j in range(nc)] for i in range(nr)]
    for i in range(nr-1):
        for j in range(nc-1):
            q=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            vv=[vs[a][b] for a,b in q]
            if len({v.index for v in vv})<3 or len(set(map(id,vv)))<4 and i==nr-2 and close_top:
                vv2=[]; [vv2.append(v) for v in vv if v not in vv2]
                if len(vv2)<3: continue
            try: f=bm.faces.new([vs[a][b] for a,b in q])
            except ValueError: continue
            for l,(a,b) in zip(f.loops,q): l[uvl].uv=(U[a,b],V[a,b])
    me=bpy.data.meshes.new(name); bm.to_mesh(me); ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth=True
    return ob

def img(path,non_color=False):
    im=bpy.data.images.load(path)
    if non_color: im.colorspace_settings.name='Non-Color'
    return im
def fabric(name,alb,nrm,rough=0.92,spec=0.04,strength=1.0,alpha=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(alb); nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    if alpha:
        nt.links.new(t.outputs['Alpha'],b.inputs['Alpha']); m.blend_method='HASHED' if hasattr(m,'blend_method') else None
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=img(nrm,True); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=strength
    nt.links.new(n.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value=0.08; b.inputs['Sheen Roughness'].default_value=0.6
    return m

# Krone
NS1,NP1=P.shape[:2]; S_=g['s']; PH=g['phi']
U=np.tile(((PH+np.pi)/(2*np.pi))[None,:],(NS1,1)); V=np.tile(S_[:,None],(1,NP1))
crown=grid_mesh('crown',P,U,V,True)
m_crown=fabric('crown',D+'crown_alb.png',D+'crown_nrm.png')
inner=bpy.data.materials.new('inner'); inner.use_nodes=True; ib=inner.node_tree.nodes['Principled BSDF']; ib.inputs['Base Color'].default_value=(0.012,0.016,0.03,1); ib.inputs['Roughness'].default_value=1; ib.inputs['Specular IOR Level'].default_value=0.02
crown.data.materials.append(m_crown); crown.data.materials.append(inner)
# Normalen nach außen
bm=bmesh.new(); bm.from_mesh(crown.data); bm.normal_update()
f0=max(bm.faces,key=lambda f:f.calc_center_median().z)
if f0.normal.z<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
bm.to_mesh(crown.data); bm.free()
sol=crown.modifiers.new('s','SOLIDIFY'); sol.thickness=0.0018; sol.offset=-1; sol.material_offset=1; sol.use_rim=True; sol.material_offset_rim=1
bpy.context.view_layer.objects.active=crown; bpy.ops.object.modifier_apply(modifier='s')

# Schirm
nt_,nu_=BP.shape[:2]; Ub=np.tile(g['bu'][None,:],(nt_,1)); Vb=np.tile(g['bt'][:,None],(1,nu_))
brim=grid_mesh('brim',BP,Ub,Vb)
bm=bmesh.new(); bm.from_mesh(brim.data); bm.normal_update()
if sum(f.normal.z for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
bm.to_mesh(brim.data); bm.free()
m_brim=fabric('brim',D+'brim_alb.png',D+'brim_nrm.png',strength=float(os.environ.get('CAP_BRIM_NS','2.2')))
_bt=[n for n in m_brim.node_tree.nodes if n.type=='TEX_IMAGE'][0]; _mx=m_brim.node_tree.nodes.new('ShaderNodeMixRGB'); _mx.blend_type='MULTIPLY'; _mx.inputs[0].default_value=1.0; _mx.inputs[2].default_value=(0.86,0.86,0.86,1)
m_brim.node_tree.links.new(_bt.outputs['Color'],_mx.inputs[1]); m_brim.node_tree.links.new(_mx.outputs[0],[n for n in m_brim.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Base Color']); brim.data.materials.append(m_brim)
sol=brim.modifiers.new('s','SOLIDIFY'); sol.thickness=0.0036; sol.offset=-1; sol.use_even_offset=True
bpy.context.view_layer.objects.active=brim; bpy.ops.object.modifier_apply(modifier='s')
bev=brim.modifiers.new('b','BEVEL'); bev.width=0.0012; bev.segments=3; bev.limit_method='ANGLE'
bpy.ops.object.modifier_apply(modifier='b')

# Schweißband innen: 32 mm hohes Band, 2,5 mm nach innen versetzt, feine Rippe
ring=P[:24].copy(); zz=ring[...,2]; keep=np.nonzero(P[:,0,2]<=0.032)[0]; R=P[:keep.max()+1].copy()
cen=np.array([0,0]); rad2=np.linalg.norm(R[...,:2],axis=-1,keepdims=True)
R[...,:2]=R[...,:2]*(1-0.0045/np.maximum(rad2,1e-6)); R[...,2]=np.minimum(R[...,2],0.032)
Ur=np.tile(((PH+np.pi)/(2*np.pi))[None,:],(R.shape[0],1))*12; Vr=np.tile(np.linspace(0,1,R.shape[0])[:,None],(1,NP1))
sw=grid_mesh('sweatband',R,Ur,Vr)
msw=bpy.data.materials.new('sweat'); msw.use_nodes=True; sb_=msw.node_tree.nodes['Principled BSDF']; sb_.inputs['Base Color'].default_value=(0.010,0.012,0.022,1); sb_.inputs['Roughness'].default_value=0.75
wv=msw.node_tree.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=60; bmp=msw.node_tree.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value=0.25
msw.node_tree.links.new(wv.outputs['Fac'],bmp.inputs['Height']); msw.node_tree.links.new(bmp.outputs['Normal'],sb_.inputs['Normal'])
sw.data.materials.append(msw); s2=sw.modifiers.new('s','SOLIDIFY'); s2.thickness=0.0012
bpy.context.view_layer.objects.active=sw; bpy.ops.object.modifier_apply(modifier='s')

# Knopf (stoffbezogen)
H=float(P[-1,0,2]); bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0088,segments=48,ring_count=24,location=(0,float(P[-1,0,1]),H+0.0005))
btn=bpy.context.active_object; btn.name='button'; btn.scale=(1,1,0.42); bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth()
btn.data.materials.append(m_crown)

# Gesticktes Helmlogo als erhabener Patch auf den Frontpanels
from PIL import Image as _I
pw,ph=_I.open(D+'patch_alb.png').size; LW=float(os.environ.get('CAP_LOGO_W','0.096')); LH=LW*ph/pw; Z0=float(os.environ.get('CAP_LOGO_Z0','0.024'))
bm=bmesh.new(); bm.from_mesh(crown.data); bm.normal_update(); bm.faces.ensure_lookup_table()
keep=[f for f in bm.faces if f.normal.y<-0.25 and f.material_index==0 and any(abs(v.co.x)<=LW/2+0.004 and Z0-0.004<=v.co.z<=Z0+LH+0.004 for v in f.verts)]
pb=bmesh.new(); uvp=pb.loops.layers.uv.new('UVMap'); vm={}
for f in keep:
    vs=[]
    for v in f.verts:
        if v.index not in vm: vm[v.index]=pb.verts.new(v.co+v.normal*0.0011)
        vs.append(vm[v.index])
    try: nf=pb.faces.new(vs)
    except ValueError: continue
    for l in nf.loops:
        co=l.vert.co; l[uvp].uv=((co.x+LW/2)/LW,(co.z-Z0)/LH)
me=bpy.data.meshes.new('patch'); pb.to_mesh(me); patch=bpy.data.objects.new('patch',me); sc.collection.objects.link(patch)
for p in me.polygons: p.use_smooth=True
m_patch=fabric('patch',D+'patch_alb.png',D+'patch_nrm.png',rough=0.55,spec=0.25,strength=1.2,alpha=True)
nt=m_patch.node_tree; t=[n for n in nt.nodes if n.type=='TEX_IMAGE'][0]; t.extension='CLIP'
patch.data.materials.append(m_patch)
print('Patch-Flächen',len(me.polygons),'Logo %.3f x %.3f m'%(LW,LH))

bpy.ops.export_scene.gltf(filepath=D+NAME+'.glb',export_format='GLB',export_image_format='AUTO')

# Rendern: Studiolicht dreht mit der Kamera
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('CAP_SAMPLES','128')); sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=float(os.environ.get('CAP_EXPOSURE','0.0'))
sc.render.resolution_x=840; sc.render.resolution_y=700; sc.render.film_transparent=False
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; wt=w.node_tree; bg=wt.nodes['Background']; bg.inputs[0].default_value=(0.9,0.9,0.92,1)
EXP=sc.view_settings.exposure
if EXP<0:   # Kamera sieht weißen Hintergrund, Beleuchtung bleibt gleich
    bg2=wt.nodes.new('ShaderNodeBackground'); bg2.inputs[0].default_value=(1,1,1,1); bg2.inputs[1].default_value=2**(-EXP)
    lp=wt.nodes.new('ShaderNodeLightPath'); mx=wt.nodes.new('ShaderNodeMixShader'); out=wt.nodes['World Output']
    wt.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); wt.links.new(bg.outputs[0],mx.inputs[1]); wt.links.new(bg2.outputs[0],mx.inputs[2]); wt.links.new(mx.outputs[0],out.inputs[0])
piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv); piv.location=(0,0.0,0.045)
for n,(rot,e) in {'key':((50,0,-35),3.0),'fill':((60,0,145),1.6),'top':((20,0,-10),2.6)}.items():
    L=bpy.data.lights.new(n,'SUN'); L.energy=e; L.angle=math.radians(25); o=bpy.data.objects.new(n,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]; o.parent=piv
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.parent=piv
cam.data.type='ORTHO'; cam.data.ortho_scale=float(os.environ.get('CAP_ORTHO','0.36'))
EL=math.radians(float(os.environ.get('CAP_EL','16'))); cam.location=(0,-2*math.cos(EL),2*math.sin(EL)); cam.rotation_euler=(math.pi/2-EL,0,0)
angs=[int(x) for x in os.environ['CAP_ANGS'].split(',')] if os.environ.get('CAP_ANGS') else list(range(8))
for i in angs:
    piv.rotation_euler=(0,0,math.radians(45*i)); sc.render.filepath=D+f'ang{i}.png'; bpy.ops.render.render(write_still=True)
if os.environ.get('CAP_KAT','1')=='1':     # Blickwinkel des Katalogfotos
    piv.rotation_euler=(0,0,math.radians(float(os.environ.get('CAP_KAT_AZ','-48')))); sc.render.filepath=D+'kat_view.png'; bpy.ops.render.render(write_still=True)
print('ok')
