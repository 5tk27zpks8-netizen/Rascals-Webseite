# Cap mit gebogenem Schirm (Folie 39): Netz aus cap_geo.npz, Texturen aus cap_tex.py -> GLB + 8 Winkel + Katalogansicht
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
NAME=os.environ.get('CAP_NAME','cap-gebogen-helm')
g=np.load(D+'cap_geo.npz'); P=g['crown']; BP=g['brim']
V_=os.environ.get('CAP_VERSCHLUSS')=='schnalle'
if V_:
    import sys; sys.path.insert(0,D); import cap_schnalle as SN
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene

def grid_mesh(name,Pts,U,V,close_top=False,weg=None):
    nr,nc=Pts.shape[:2]; bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap')
    vs=[[bm.verts.new(Pts[i,j]) for j in range(nc)] for i in range(nr)]
    for i in range(nr-1):
        for j in range(nc-1):
            if weg is not None and weg[i,j]: continue
            q=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            vv=[vs[a][b] for a,b in q]
            if len({v.index for v in vv})<3 or len(set(map(id,vv)))<4 and i==nr-2 and close_top:
                vv2=[]; [vv2.append(v) for v in vv if v not in vv2]
                if len(vv2)<3: continue
            try: f=bm.faces.new([vs[a][b] for a,b in q])
            except ValueError: continue
            for l,(a,b) in zip(f.loops,q): l[uvl].uv=(U[a,b],V[a,b])
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    me=bpy.data.meshes.new(name); bm.to_mesh(me); ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth=True
    return ob

def img(path,non_color=False):
    im=bpy.data.images.load(path)
    if non_color: im.colorspace_settings.name='Non-Color'
    return im
def fabric(name,alb,nrm,rough=1.0,spec=0.015,strength=1.0,alpha=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(alb); nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    if alpha:
        nt.links.new(t.outputs['Alpha'],b.inputs['Alpha']); m.blend_method='HASHED' if hasattr(m,'blend_method') else None
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=img(nrm,True); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=strength
    nt.links.new(n.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value=0.0; b.inputs['Sheen Roughness'].default_value=0.6
    return m

# Krone
NS1,NP1=P.shape[:2]; S_=g['s']; PH=g['phi']
U=np.tile(((PH+np.pi)/(2*np.pi))[None,:],(NS1,1)); _G=__import__('json').load(open(D+'cap_geo.json')); _av=lambda s_: np.interp(s_,_G['s'],np.array(_G['arc'])/_G['arc'][-1]); V=_av(np.tile(S_[:,None],(1,NP1)))
weg=None; Pk=P
if V_:
    FL=SN.Flaeche(P,PH,S_); Pk,PH2,SS2,weg=SN.ausschnitt(PH,S_,P,FL); U=(PH2+np.pi)/(2*np.pi); V=_av(SS2)
crown=grid_mesh('crown',Pk,U,V,True,weg)
m_crown=fabric('crown',D+'crown_alb.png',D+'crown_nrm.png',strength=0.8)
inner=bpy.data.materials.new('inner'); inner.use_nodes=True; ib=inner.node_tree.nodes['Principled BSDF']; ib.inputs['Base Color'].default_value=(0.012,0.016,0.03,1); ib.inputs['Roughness'].default_value=1; ib.inputs['Specular IOR Level'].default_value=0.02
crown.data.materials.append(m_crown); crown.data.materials.append(inner)
# Normalen nach außen
bm=bmesh.new(); bm.from_mesh(crown.data); bm.normal_update()
f0=max(bm.faces,key=lambda f:f.calc_center_median().z)
if f0.normal.z<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
bm.to_mesh(crown.data); bm.free()
sol=crown.modifiers.new('s','SOLIDIFY'); sol.thickness=0.0018; sol.offset=-1; sol.material_offset=1; sol.use_rim=True; sol.material_offset_rim=int(os.environ.get('CAP_RAND_INNEN','1'))
bpy.context.view_layer.objects.active=crown; bpy.ops.object.modifier_apply(modifier='s')

# Schirm
# Oberseite, halbrunde Kante und Unterseite als ein Netz (Solidify+Bevel rundet nicht: die winzigen Flaechen an den Schirmenden begrenzen die Rundung)
nt_,nu_=BP.shape[:2]; T_=0.0030; FM=g['flach_mm']; FL_=g['flach']; NK=10
_un=lambda a: a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def _gl1(a,k=2):                                              # Normalen quer glaetten, Enden sauber
    for _ in range(k): a=np.concatenate([a[:1],(a[:-2]+2*a[1:-1]+a[2:])/4,a[-1:]]); 
    return a
_ec=BP[-1]; _tg=_un(np.gradient(_ec,axis=0))                  # Kantentangente
_nb=np.cross(np.gradient(BP,axis=1),np.gradient(BP,axis=0)); _nb=_un(_nb); _nb*=np.sign(_nb[...,2:].sum())
_nb[:,:3]=_nb[:,3:4]; _nb[:,-3:]=_nb[:,-4:-3]; _nb[0]=_nb[1]
_ne=_un(_gl1(_nb[-1])); _oe=_un(np.cross(_tg,_ne)); _oe*=np.sign(np.sum(_oe*(_ec-BP[0]),-1).sum())
_ft=_un(np.gradient(FL_[-1],axis=0)); _fo=np.stack([_ft[:,1],-_ft[:,0]],-1); _fo*=np.sign(np.sum(_fo*(FL_[-1]-FL_[0]),-1).sum())
_th=np.linspace(0,np.pi,NK+1)[1:-1]
_rand=np.stack([_ec-_ne*T_/2+T_/2*(_ne*np.cos(a)+_oe*np.sin(a)) for a in _th]); _rf=np.stack([FL_[-1]+_fo*T_/2*a*1000 for a in _th])
_unt=BP[::-1]-_nb[::-1]*T_
_rand=_rand+(_unt[0]-(_ec-_ne*T_))[None]*((1-np.cos(_th))/2)[:,None,None]
ALLP=np.concatenate([BP,_rand,_unt,BP[:1]]); ALLF=np.concatenate([FL_,_rf,FL_[::-1],FL_[:1]])/FM
brim=grid_mesh('brim',ALLP,ALLF[...,0],np.clip(ALLF[...,1],0,1))
m_brim=fabric('brim',D+'brim_alb.png',D+'brim_nrm.png',strength=float(os.environ.get('CAP_BRIM_NS','0.9')))
_kr=np.array([float(x) for x in os.environ.get('CAP_NAVY','31,37,52').split(',')])/255; _kr=((_kr+0.055)/1.055)**2.4*1.15                 # Kante: glatte Einfassung ohne Koeper
m_ka=bpy.data.materials.new('schirmkante'); m_ka.use_nodes=True; _b=m_ka.node_tree.nodes['Principled BSDF']; _b.inputs['Base Color'].default_value=(*_kr,1); _b.inputs['Roughness'].default_value=1; _b.inputs['Specular IOR Level'].default_value=0.015
brim.data.materials.append(m_brim); brim.data.materials.append(m_ka)
for k_,p in enumerate(brim.data.polygons):
    r_=k_//(nu_-1); p.material_index=1 if nt_-1+NK//2<=r_<nt_-1+NK else 0
bm=bmesh.new(); bm.from_mesh(brim.data); bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(brim.data); bm.free()
assert len(brim.data.polygons)>=(len(ALLP)-1)*(nu_-1)

# Schweißband innen: 32 mm hohes Band, 2,5 mm nach innen versetzt, feine Rippe
ring=P[:24].copy(); zz=ring[...,2]; keep=np.nonzero(P[:,0,2]<=0.032)[0]; R=P[:keep.max()+1].copy()
cen=np.array([0,0]); rad2=np.linalg.norm(R[...,:2],axis=-1,keepdims=True)
R[...,:2]=R[...,:2]*(1-0.0045/np.maximum(rad2,1e-6)); R[...,2]=np.minimum(R[...,2],0.032)
Ur=np.tile(((PH+np.pi)/(2*np.pi))[None,:],(R.shape[0],1))*12; Vr=np.tile(np.linspace(0,1,R.shape[0])[:,None],(1,NP1))
wsw=None
if V_: wsw=SN.ausschnitt(PH,S_,P,FL,0.021)[3][:R.shape[0]-1]
sw=grid_mesh('sweatband',R,Ur,Vr,weg=wsw)
msw=bpy.data.materials.new('sweat'); msw.use_nodes=True; sb_=msw.node_tree.nodes['Principled BSDF']; sb_.inputs['Base Color'].default_value=(0.020,0.024,0.040,1); sb_.inputs['Roughness'].default_value=1.0; sb_.inputs['Specular IOR Level'].default_value=0.02
wv=msw.node_tree.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=60; bmp=msw.node_tree.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value=0.25
msw.node_tree.links.new(wv.outputs['Fac'],bmp.inputs['Height']); msw.node_tree.links.new(bmp.outputs['Normal'],sb_.inputs['Normal'])
sw.data.materials.append(msw); s2=sw.modifiers.new('s','SOLIDIFY'); s2.thickness=0.0012
bpy.context.view_layer.objects.active=sw; bpy.ops.object.modifier_apply(modifier='s')

# Knopf (stoffbezogen)
H=float(P[-1,0,2]); bpy.ops.mesh.primitive_uv_sphere_add(radius=float(os.environ.get('CAP_KNOPF','0.0088')),segments=48,ring_count=24,location=(0,float(P[-1,0,1]),H+0.0008))
btn=bpy.context.active_object; btn.name='button'; btn.scale=(1,1,0.42*(0.0088/float(os.environ.get('CAP_KNOPF','0.0088')))**2); bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth()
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
from scipy.ndimage import distance_transform_edt, map_coordinates
_al=np.array(_I.open(D+'patch_alb.png').resize((512,int(512*ph/pw))).split()[-1])/255.; _dt=distance_transform_edt(np.pad(_al>0.4,2))[2:-2,2:-2]*LW/512; _da=distance_transform_edt(_al<=0.4)*LW/512
def _smp(M,x,z): return float(map_coordinates(M,[[ (1-(z-Z0)/LH)*M.shape[0]-.5],[(x+LW/2)/LW*M.shape[1]-.5]],order=1,mode='nearest')[0])
bmesh.ops.subdivide_edges(pb,edges=pb.edges[:],cuts=2,use_grid_fill=True); pb.normal_update(); pb.verts.index_update()
def _aus(x,z): return max(abs(x)-LW/2,Z0-z,z-Z0-LH,0)
_far={v:max(_smp(_da,v.co.x,v.co.z),_aus(v.co.x,v.co.z)) for v in pb.verts}
bmesh.ops.delete(pb,geom=[f for f in pb.faces if min(_far[v] for v in f.verts)>0.0012],context='FACES')
pb.verts.ensure_lookup_table(); _no={v:v.normal.copy() for v in pb.verts}
for v in pb.verts:
    q=min(max(_smp(_dt,v.co.x,v.co.z)/0.0016,0),1); v.co+=_no[v]*(-0.0011+0.00014+float(os.environ.get('CAP_PATCH_H','0.0010'))*math.sqrt(q*(2-q)))
me=bpy.data.meshes.new('patch'); pb.to_mesh(me); patch=bpy.data.objects.new('patch',me); sc.collection.objects.link(patch)
for p in me.polygons: p.use_smooth=True
m_patch=fabric('patch',D+'patch_alb.png',D+'patch_nrm.png',rough=0.55,spec=0.25,strength=1.2,alpha=True)
nt=m_patch.node_tree; t=[n for n in nt.nodes if n.type=='TEX_IMAGE'][0]; t.extension='CLIP'
patch.data.materials.append(m_patch)
print('Patch-Flächen',len(me.polygons),'Logo %.3f x %.3f m'%(LW,LH))

if V_:
    def band(name,G,U,V,mat,mod=None):
        o=grid_mesh(name,G,U,V); b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-6); bmesh.ops.holes_fill(b,edges=[x for x in b.edges if x.is_boundary],sides=0); bmesh.ops.recalc_face_normals(b,faces=b.faces[:]); b.to_mesh(o.data); b.free(); o.data.materials.append(mat); return o
    def aussen(o,ref=(0,1,0)):       # Normalen: die Sichtseite zeigt nach hinten/aussen
        b=bmesh.new(); b.from_mesh(o.data); b.normal_update(); f=max(b.faces,key=lambda f:f.calc_center_median().y*1.0)
        if f.normal.y<0: bmesh.ops.reverse_faces(b,faces=b.faces[:])
        b.to_mesh(o.data); b.free()
    m_ri=fabric('riemen',D+'riemen_alb.png',D+'riemen_nrm.png'); m_ei=fabric('einfassung',D+'einfass_alb.png',D+'einfass_nrm.png')
    G,u,w=SN.einfassung(FL); e=band('einfassung',G,np.tile(u/0.140,(len(w),1)),np.tile(1-w[:,None]/0.024,(1,len(u))),m_ei); 
    A0=float(os.environ.get('CAP_SCHNALLE_A','0.004')); E=SN.W+0.017; Hs,Bs,w_=0.0244,0.0224,0.0020
    def rie(name,weg_,d,um=0.):
        G,a,v=SN.riemen(FL,weg_,d); o=band(name,G,np.tile((a+um)/0.122,(len(v),1)),np.tile((v[:,None]+SN.SB/2)/SN.SB,(1,len(a))),m_ri); return o
    pi=math.pi; ab=A0+Bs/2-w_/2; nb=-0.0026; r_=0.0034
    rie('riemen_lang',[(-E,-0.0033),(A0-0.012,-0.0033),(A0+0.0030,-0.0029)]+SN.bogenweg(A0+0.0040,-0.0044,0.0015,pi/2,-pi/2)+[(A0-0.012,-0.0060),(-E,-0.0060)],0.0013,0.030)
    rie('riemen_lasche',[(E,-0.0033),(ab+0.0105,-0.0033),(ab+0.0060,-0.0022),(ab+0.0025,nb+r_-0.0003)]+SN.bogenweg(ab,nb,r_,pi/2,3*pi/2)+[(ab+0.0060,-0.0061),(E,-0.0061)],0.0013,-0.0015)
    # Schnalle: Rahmen + leicht gewoelbte Klemmplatte
    mm_=fabric('metall',D+'metall_alb.png',D+'metall_nrm.png',rough=0.34,spec=0.5,strength=0.5); pb_=[n for n in mm_.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; pb_.inputs['Metallic'].default_value=0.85; pb_.inputs['Sheen Weight'].default_value=0
    C,X,Y,N=SN.starr(FL,A0,0.0)
    def rr(w,h,r,k=8):
        o=[]
        for cx,cy,t0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
            o+=[(cx+r*math.cos(math.radians(t0+90*i/k)),cy+r*math.sin(math.radians(t0+90*i/k))) for i in range(k+1)]
        return np.array(o)
    def ring(name,schichten,deckel):
        bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap'); vs=[]; uv={}
        for pts,z,cx in schichten:
            row=[]
            for x,y in pts:
                zz=(z if not callable(z) else z(x,y))-0.0006-(x+cx)**2/0.194
                v=bm.verts.new(C+X*(x+cx)+Y*y+N*zz); uv[v]=(x/0.03+.5,y/0.03+.5); row.append(v)
            vs.append(row)
        n=len(vs[0]); K=len(vs); pa=range(K-1) if deckel else range(K)
        for i in pa:
            for j in range(n if deckel else n-1): bm.faces.new([vs[i][j],vs[i][(j+1)%n],vs[(i+1)%K][(j+1)%n],vs[(i+1)%K][j]])
        # Rahmen: gerades Stegstueck (j=n-1) steckt in der Riemenschlaufe und blitzte im Browser durch, deshalb weggelassen
        if deckel: bm.faces.new(vs[-1]); bm.faces.new(vs[0][::-1])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        for f in bm.faces:
            f.smooth=True
            for l in f.loops: l[uvl].uv=uv[l.vert]
        bm.verts.index_update(); bm.normal_update(); nn=[v.normal.copy() for v in bm.verts]
        if deckel:                                       # Deckflaeche: exakte Normalen, sonst zeigt der Browser Dreiecke
            for i in range(5,K):
                for v,(x,y) in zip(vs[i],schichten[i][0]): nn[v.index]=Vector(N+Y*(0.0014*y/(bh/2)**2)+X*((x+schichten[i][2])/0.097)).normalized()
        me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.normals_split_custom_set_from_vertices([tuple(q) for q in nn]); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); me.materials.append(mm_); return o
    prof=[(0,.0004),(.0000,-.0006),(.0002,-.0012),(.0008,-.0016)]
    aus=[(rr(Bs-2*i,Hs-2*i,0.0032-i*.6),z,0) for i,z in ((.0006,-.0028),(0.,-.0022),(0.,-.0008),(.0003,-.0002),(.0009,.0001),(w_-.0007,.0001),(w_-.0002,-.0002),(w_,-.0008),(w_,-.0022),(w_-.0005,-.0028))]
    ring('schnalle_rahmen',aus,False)
    bw,bh=0.0160,0.0194; cx=-0.0012; wo=lambda k:(lambda x,y:k+0.0007*(1-(y/(bh/2))**2))
    pl=[(rr(bw-2*i,bh-2*i,max(0.0022-i*.6,.0002)),wo(z),cx) for i,z in ((.0004,-.0024),(0.,-.0018),(0.,-.0008),(.0002,-.0003),(.0007,-.00005),(.0016,.0),(.0028,.0),(.0042,.0),(.0056,.0),(.0070,.0))]
    ring('schnalle_platte',pl,True)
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
angs=[int(x) for x in os.environ['CAP_ANGS'].split(',') if int(x)>=0] if os.environ.get('CAP_ANGS') else list(range(8))
for i in angs:
    piv.rotation_euler=(0,0,math.radians(45*i)); sc.render.filepath=D+f'ang{i}.png'; bpy.ops.render.render(write_still=True)
if os.environ.get('CAP_NAH'):
    EL=math.radians(16); cam.location=(0,-2*math.cos(EL),2*math.sin(EL)); cam.rotation_euler=(math.pi/2-EL,0,0)
    piv.rotation_euler=(0,0,math.radians(180)); cam.data.ortho_scale=0.125; piv.location=(0,0,-0.004); sc.render.resolution_x=1200; sc.render.resolution_y=800; sc.render.filepath=D+'nah.png'; bpy.ops.render.render(write_still=True)
    piv.rotation_euler=(0,0,math.radians(218)); sc.render.filepath=D+'nah2.png'; bpy.ops.render.render(write_still=True)
if os.environ.get('CAP_KAT','1')=='1':     # Blickwinkel des Katalogfotos
    from mathutils import Matrix                             # im Foto liegt die Cap auf: vorn leicht angehoben
    M_=Matrix.Rotation(-math.radians(float(os.environ.get('CAP_KAT_KIPP','12'))),4,'X')
    for o in sc.objects:
        if o.type=='MESH': o.matrix_world=M_@o.matrix_world
    piv.location=(0,0,0.045); cam.data.ortho_scale=float(os.environ.get('CAP_ORTHO','0.36')); sc.render.resolution_x=840; sc.render.resolution_y=700
    piv.rotation_euler=(0,0,math.radians(float(os.environ.get('CAP_KAT_AZ','-48')))); EL=math.radians(float(os.environ.get('CAP_KAT_EL','7'))); cam.location=(0,-2*math.cos(EL),2*math.sin(EL)); cam.rotation_euler=(Matrix.Rotation(math.pi/2-EL,4,'X')@Matrix.Rotation(math.radians(float(os.environ.get('CAP_KAT_ROLL','0'))),4,'Z')).to_euler(); sc.render.filepath=D+'kat_view.png'; bpy.ops.render.render(write_still=True)
print('ok')
