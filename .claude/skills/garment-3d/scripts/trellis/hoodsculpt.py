# Kapuze hinten als runder Beutel mit flacher U-Unterkante (Katalog Folie 7 Rückansicht):
# Bereich verfeinern, Ziel-Abstand zum Rücken je (x,z), nur nach außen schieben, Verschiebung glätten.
import bpy,bmesh,os,numpy as np
from mathutils import Vector
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'
E=lambda k,d: float(os.environ.get(k,d))
ZB,F,R,WH,DD=E('HS_ZB','0.285'),E('HS_FLAT','0.065'),E('HS_RISE','0.07'),E('HS_WH','0.175'),E('HS_D','0.05')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data; M=ob.matrix_world; Mi=M.inverted()
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=float(os.environ.get('HS_MD','1e-7')))
W=lambda v: M@v.co
reg=[e for e in bm.edges if all((lambda p:(p.y>0.02 and p.z>0.22 and p.z<E('HS_ZMAX','0.40') and abs(p.x)<WH+0.05))(W(v)) for v in e.verts)]
for _ in range(int(E('HS_SUB','2'))):
    bmesh.ops.subdivide_edges(bm,edges=reg,cuts=1,use_grid_fill=True)
    reg=[e for e in bm.edges if all((lambda p:(p.y>0.02 and p.z>0.22 and p.z<E('HS_ZMAX','0.40') and abs(p.x)<WH+0.05))(W(v)) for v in e.verts)]
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
bm.normal_update(); bm.verts.ensure_lookup_table()
P=np.array([W(v)[:] for v in bm.verts]); NY=np.array([(M.to_3x3()@v.normal).normalized().y for v in bm.verts])
# Rückenebene je x: hinterste Lage bei z 0.20-0.24
xb=np.arange(-0.25,0.2501,0.01); yb=[]
for x in xb:
    m=(np.abs(P[:,0]-x)<0.012)&(P[:,2]>0.20)&(P[:,2]<0.24)&(NY>0.3); yb.append(np.percentile(P[m,1],90) if m.sum()>2 else np.nan)
yb=np.array(yb); g=~np.isnan(yb); yb=np.interp(xb,xb[g],yb[g])
ss=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
ax=np.abs(P[:,0]); ze=ZB+R*(np.maximum(ax-F,0)/(WH-F))**E('HS_POW','2.5')
s=ss(ze-0.004,ze+0.022,P[:,2]); wt=1-ss(E('HS_TOP0','0.39'),E('HS_TOP1','0.46'),P[:,2])
prof=np.sqrt(np.clip(1-(ax/WH)**E('HS_PP','4'),0,1))
yt=np.interp(P[:,0],xb,yb)+DD*prof*s
dy=np.where((NY>0.15)&(ax<WH)&(P[:,2]>ze-0.03),np.maximum(yt-P[:,1],0)*wt,0)
# Verschiebung über Nachbarn glätten (keine Stufen)
nb=[[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
for _ in range(int(E('HS_SM','25'))):
    dy=0.5*dy+0.5*np.array([dy[n].mean() if n else 0 for n in nb])*(dy>0)+0.5*dy*0*(dy<=0)
for v,d in zip(bm.verts,dy):
    if d>1e-4: w=W(v); w.y+=d; v.co=Mi@w
print('Kapuzenbeutel: Punkte bewegt',int((dy>1e-4).sum()),'max',round(float(dy.max()),3),'Flächen',len(bm.faces))
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=True
# Normalen wie in smooth.py: über verschweißte Positionen flächengewichtet gemittelt (keine Kanten an Nähten/Doppellagen)
me.update(); acc={}
key=lambda c:(round(c.x,5),round(c.y,5),round(c.z,5))
for f in me.polygons:
    n=f.normal*f.area
    for vi in f.vertices: k=key(me.vertices[vi].co); acc[k]=acc.get(k,Vector((0,0,0)))+n
me.normals_split_custom_set_from_vertices([acc[key(v.co)].normalized() if acc[key(v.co)].length>0 else v.normal for v in me.vertices])
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
