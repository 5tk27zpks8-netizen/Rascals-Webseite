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
reg=[e for e in bm.edges if all((lambda p:(p.y>0.02 and p.z>E('HS_ZMIN','0.22') and p.z<E('HS_ZMAX','0.40') and abs(p.x)<WH+0.05))(W(v)) for v in e.verts)]
for _ in range(int(E('HS_SUB','2'))):
    bmesh.ops.subdivide_edges(bm,edges=reg,cuts=1,use_grid_fill=True)
    reg=[e for e in bm.edges if all((lambda p:(p.y>0.02 and p.z>E('HS_ZMIN','0.22') and p.z<E('HS_ZMAX','0.40') and abs(p.x)<WH+0.05))(W(v)) for v in e.verts)]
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
if os.environ.get('HS_MODE','')=='dome':
    # Kuppel: weicher Übergang in den Rücken (keine Kante/Schlitze), oben rund
    Z0,Z1,ZC,ZT=E('HS_Z0','0.19'),E('HS_Z1','0.31'),E('HS_ZC','0.34'),E('HS_ZT','0.475')
    pz=np.where(P[:,2]<ZC,ss(Z0,Z1,P[:,2]),np.sqrt(np.clip(1-((P[:,2]-ZC)/(ZT-ZC))**2,0,1)))
    yt=np.interp(P[:,0],xb,yb)+DD*prof*pz; wt=np.ones_like(wt)
    dy=np.where((NY>E('HS_NY','0.15'))&(ax<WH)&(P[:,2]>Z0)&(P[:,2]<ZT),np.maximum(yt-P[:,1],0),0)
else:
    yt=np.interp(P[:,0],xb,yb)+DD*prof*s
    dy=np.where((NY>0.15)&(ax<WH)&(P[:,2]>ze-0.03),np.maximum(yt-P[:,1],0)*wt,0)
# Verschiebung über Nachbarn glätten (keine Stufen)
nb=[[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
for _ in range(int(E('HS_SM','25'))):
    dy=0.5*dy+0.5*np.array([dy[n].mean() if n else 0 for n in nb])*(dy>0)+0.5*dy*0*(dy<=0)
for v,d in zip(bm.verts,dy):
    if d>1e-4: w=W(v); w.y+=d; v.co=Mi@w
# Falten/Schlitze am Kapuzenansatz glätten: nur Rückseiten-Punkte, nur y (Höhenfeld), nur maskierte Nachbarn
YS=int(E('HS_YSMOOTH','0'))
if YS:
    bm.normal_update(); P2=np.array([W(v)[:] for v in bm.verts]); NY2=np.array([(M.to_3x3()@v.normal).normalized().y for v in bm.verts])
    msk=(NY2>E('HS_YS_NY','0.2'))&(np.abs(P2[:,0])<E('HS_YS_W','0.19'))&(P2[:,2]>E('HS_YS_Z0','0.21'))&(P2[:,2]<E('HS_YS_Z1','0.36'))&(P2[:,1]>0.1)
    nbm=[[k for k in n if msk[k]] for n in nb]; y=P2[:,1].copy(); idx=np.where(msk)[0]
    for _ in range(YS):
        y2=y.copy()
        for i in idx:
            if nbm[i]: y2[i]=0.5*y[i]+0.5*y[nbm[i]].mean()
        y=np.maximum(y2,P2[:,1]) if os.environ.get('HS_YS_OUT','1')=='1' else y2
    for i in idx:
        v=bm.verts[i]; w=W(v); w.y=y[i]; v.co=Mi@w
    print('Kapuzenansatz geglättet',len(idx),'Punkte, max',round(float((y-P2[:,1]).max()),3))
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
