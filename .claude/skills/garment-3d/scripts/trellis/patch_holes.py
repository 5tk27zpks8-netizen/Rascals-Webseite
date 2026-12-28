# Löcher/Schlitze im TRELLIS-Netz (Ärmelansatz) mit glatten Stoffflicken überdecken:
# lokale Rasterstrahlen auf die Außenfläche, Dünnplatten-Spline für Höhe und UV aus den gültigen Treffern,
# Flicken 0,6 mm über der Fläche, gleiche UVs wie der Stoff ringsum -> Textur läuft durch.
import bpy, bmesh, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import RBFInterpolator
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data
bm=bmesh.new(); bm.from_mesh(me); bm.transform(ob.matrix_world); bm.faces.ensure_lookup_table(); bvh=BVHTree.FromBMesh(bm)
uvl=bm.loops.layers.uv.active
def uv_at(fi,p):
    f=bm.faces[fi]; vs=[l.vert.co for l in f.loops]; uvs=[l[uvl].uv for l in f.loops]
    from mathutils.interpolate import poly_3d_calc
    w=poly_3d_calc(vs,p); return sum((uvs[i]*w[i] for i in range(len(w))),Vector((0,0)))
new=bmesh.new(); nuv=new.loops.layers.uv.new('UVMap')
# freie Flächen im UV-Atlas suchen (Flicken bekommen eigene Texel, sonst überschreiben sie fremde Stellen)
from PIL import Image as _I, ImageDraw as _D
from scipy.ndimage import distance_transform_edt
RU=1024; _im=_I.new('L',(RU,RU),0); _dr=_D.Draw(_im)
for f in bm.faces:
    _dr.polygon([(l[uvl].uv.x*RU,(1-l[uvl].uv.y)*RU) for l in f.loops],fill=1)
occ=np.array(_im)
free=(occ==0).astype(np.uint8); FIELDS=[]; free[:4]=0; free[-4:]=0; free[:,:4]=0; free[:,-4:]=0
for spec in os.environ.get('OV_PATCHES','0.28,-0.07,0.26,0.2,-0.98,0.0,0.105;-0.18,0.05,0.47,-0.3,0.0,0.95,0.06').split(';'):
    cx,cy,cz,nx,ny,nz,R=[float(x) for x in spec.split(',')]
    c=Vector((cx,cy,cz)); n=Vector((nx,ny,nz)).normalized(); t1=n.cross(Vector((0,0,1))); t1=(t1 if t1.length>0.1 else n.cross(Vector((1,0,0)))).normalized(); t2=n.cross(t1)
    G=41; A=np.linspace(-R,R,G); ok=np.zeros((G,G),bool); Hh=np.zeros((G,G)); UV=np.zeros((G,G,2))
    for i,a in enumerate(A):
        for j,b in enumerate(A):
            o=c+t1*a+t2*b+n*0.08; h=bvh.ray_cast(o,-n,0.2)
            if h[0] is not None and h[1].dot(n)>float(os.environ.get('OV_PATCH_DOT','0.65')):
                ok[i,j]=True; Hh[i,j]=(h[0]-c).dot(n); UV[i,j]=uv_at(h[2],h[0])
    AA,BB=np.meshgrid(A,A,indexing='ij'); rr=np.sqrt(AA**2+BB**2)/R
    # Lochzone: ungültige Treffer oder Sprung nach innen gegenüber den Nachbarn
    from scipy import ndimage
    med=ndimage.median_filter(np.where(ok,Hh,np.nan_to_num(np.nanmedian(np.where(ok,Hh,np.nan)))),5)
    clo=ndimage.grey_closing(np.where(ok,Hh,med),size=(G//2,G//2))
    bad=(~ok)|(Hh<clo-0.008)
    bad&=rr<0.85
    good=ok&~bad&(rr<1.0)
    X=np.stack([AA[good],BB[good]],1)
    fh=RBFInterpolator(X,Hh[good],kernel='thin_plate_spline',smoothing=1e-6); fu=RBFInterpolator(X,UV[good],kernel='thin_plate_spline',smoothing=1e-6)
    Q=np.stack([AA.ravel(),BB.ravel()],1); hP=fh(Q).reshape(G,G); uP=fu(Q).reshape(G,G,2)
    cover=ndimage.binary_dilation(bad,iterations=3)&(rr<1.0)
    if not bad.any(): print('kein Loch bei',spec); continue
    idx={}
    dB=ndimage.distance_transform_edt(~bad)   # Abstand zum Loch in Rasterzellen: Rand taucht unter die Stoffhaut
    offs=0.0006-float(os.environ.get('OV_PATCH_SINK','0.0018'))*np.clip(dB/3.0,0,1)
    for i in range(G):
        for j in range(G):
            if cover[i,j]:
                p=c+t1*AA[i,j]+t2*BB[i,j]+n*(hP[i,j]+offs[i,j]); idx[(i,j)]=new.verts.new(p)
    # Quadrat im freien Atlasbereich: Seitenlänge nach Texeldichte (ca. 1,1 mm/px bei 2048)
    side_m=2*R; px_need=int(np.ceil(side_m/0.0011/2))+4          # in RU=1024-Pixeln
    dt=distance_transform_edt(free)
    yy,xx=np.unravel_index(np.argmax(dt),dt.shape); half=min(px_need//2,int(dt[yy,xx])-2)
    if half<8: print('kein Platz im Atlas fuer',spec); continue
    free[max(yy-half-2,0):yy+half+3,max(xx-half-2,0):xx+half+3]=0
    for i in range(G-1):
        for j in range(G-1):
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if all(k in idx for k in q):
                f=new.faces.new([idx[k] for k in q])
                for l,k in zip(f.loops,q):
                    u=(xx+(k[0]/(G-1)*2-1)*half)/RU; v=1-(yy+(k[1]/(G-1)*2-1)*half)/RU
                    l[nuv].uv=Vector((u,v))
    print('Atlasfeld',xx,yy,'halbe Kante',half,'px (von',px_need//2,')')
    FIELDS.append([int(xx),int(yy),int(half)])
    print('Flicken',spec,'Loch-Raster',int(bad.sum()),'Flicken-Raster',int(cover.sum()))
# Flicken in das Stoffnetz übernehmen (gleiches Material, gleiche UV-Ebene)
new.normal_update()
for f in new.faces:
    ctr=f.calc_center_median(); h=bvh.find_nearest(ctr)
    if h[0] is not None and f.normal.dot(ctr-h[0])<0: f.normal_flip()
pm=bpy.data.meshes.new('flicken'); new.to_mesh(pm); po=bpy.data.objects.new('flicken',pm); bpy.context.scene.collection.objects.link(po)
po.matrix_world=ob.matrix_world.inverted()@po.matrix_world*0+ob.matrix_world.inverted() if False else po.matrix_world
for mtl in me.materials: pm.materials.append(mtl)
for p in pm.polygons: p.use_smooth=True
# Weltkoordinaten -> Objektkoordinaten des Stoffs, dann zusammenfügen
pm.transform(ob.matrix_world.inverted()); po.matrix_world=ob.matrix_world
bpy.ops.object.select_all(action='DESELECT'); po.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active=ob; bpy.ops.object.join()
uvn=ob.data.uv_layers
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
print('sweater.glb mit Flicken', len(ob.data.polygons))
import json as _j; _j.dump({'RU':RU,'fields':FIELDS},open(D+'patch_fields.json','w'))
