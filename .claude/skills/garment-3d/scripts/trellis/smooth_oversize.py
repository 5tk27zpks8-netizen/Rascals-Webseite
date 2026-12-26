# Oversize: TRELLIS-Form übernehmen, Seitenverhältnis auf den Katalog bringen (B/H 0,85 statt 0,96), neu exportieren (Normalen über verschweißte Positionen gemittelt)
import bpy, bmesh, os
from mathutils import Vector, Matrix
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater_orig.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
SX,SZ=float(os.environ.get('OV_SX','0.931')),float(os.environ.get('OV_SZ','1.074'))
ob.data.transform(ob.matrix_world.inverted()@Matrix.Diagonal((SX,1.0,SZ,1.0))@ob.matrix_world)
bm=bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
# Delle hinten unten links (TRELLIS-Fehler, im Katalog glatt): Punkte in der Ellipse als Membran glätten, Rand fest
import numpy as np
bm.verts.ensure_lookup_table()
W=ob.matrix_world; key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5))
grp={}; [grp.setdefault(key(v),[]).append(v) for v in bm.verts]
G=list(grp.values()); gi={id(v):k for k,g in enumerate(G) for v in g}
Pw=np.array([(W@g[0].co)[:] for g in G])
nb=[set() for _ in G]
for e in bm.edges:
    a,b=gi[id(e.verts[0])],gi[id(e.verts[1])]
    if a!=b: nb[a].add(b); nb[b].add(a)
CX,CZ,RX,RZ=[float(x) for x in os.environ.get('OV_DENT','0.27,-0.22,0.09,0.12').split(',')]
r=((Pw[:,0]-CX)/RX)**2+((Pw[:,2]-CZ)/RZ)**2
reg=np.where((r<1)&(Pw[:,1]>-0.10))[0]; w=np.clip((1-r[reg])/0.35,0,1)   # weicher Rand
nbl=[np.array(sorted(nb[k])) for k in reg]
for it in range(int(os.environ.get('OV_DENT_IT','0'))):
    avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(reg,nbl)])
    Pw[reg]+=(avg-Pw[reg])*(0.5*w)[:,None]
Wi=W.inverted()
for k in reg:
    co=Wi@__import__('mathutils').Vector(Pw[k])
    for v in G[k]: v.co=co
print('Delle geglättet, Punkte',len(reg))
# Taubin-Glättung über verschweißte Gruppen: schließt flache Spalten/Kerben (Schulternaht), erhält Volumen
# Kerben/Schlitze zwischen Ärmel und Rumpf (TRELLIS): je Ellipsoid Membran-Glättung, Rand fest -> Fläche spannt über die Kerbe
for spec in os.environ.get('OV_SLOTS','').split(';'):
    if not spec: continue
    cx,cy,cz,rx,ry,rz=[float(x) for x in spec.split(',')]
    r=((Pw[:,0]-cx)/rx)**2+((Pw[:,1]-cy)/ry)**2+((Pw[:,2]-cz)/rz)**2
    reg=np.where(r<1)[0]; w=np.clip((1-r[reg])/0.2,0,1); nbl=[np.array(sorted(nb[k])) for k in reg]
    for it in range(int(os.environ.get('OV_SLOT_IT','400'))):
        avg=np.array([Pw[n].mean(0) for n in nbl]); Pw[reg]+=(avg-Pw[reg])*(0.6*w)[:,None]
    print('Schlitz geschlossen',spec,'Punkte',len(reg))
# Spalten füllen: Referenz = stark Taubin-geglättete Fläche; Punkte, die tiefer als OV_GAP (m) nach innen liegen, auf die Referenz
GI=int(os.environ.get('OV_GAP_IT','0')); GAP=float(os.environ.get('OV_GAP','0.010'))
if GI:
    allk=np.arange(len(G)); nba=[np.array(sorted(x)) for x in nb]
    Q=Pw.copy()
    for it in range(GI):
        for lam in (0.5,-0.53):
            Q+=lam*(np.array([Q[n].mean(0) if len(n) else Q[k] for k,n in zip(allk,nba)])-Q)
    # Normale der Referenz über Nachbarschaft (nach außen: weg vom Schwerpunkt des Teils in x/y)
    c=Q.mean(0); out=Q-c; out[:,2]*=0.3; out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9
    dep=np.einsum('ij,ij->i',Q-Pw,out)          # >0: Punkt liegt innen
    m=dep>GAP
    # weich: Nachbarn der Spaltpunkte teilweise mitnehmen
    wgt=m.astype(float)
    for _ in range(3): wgt=np.maximum(wgt,np.array([wgt[n].mean()*0.8 if len(n) else 0 for n in nba]))
    Pw=Pw+(Q-Pw)*wgt[:,None]
    print('Spalten gefüllt: Punkte',int(m.sum()),'weich',int((wgt>0.05).sum()))
TI=int(os.environ.get('OV_TAUBIN','30'))
if TI:
    allk=np.arange(len(G)); nba=[np.array(sorted(x)) for x in nb]
    deg=np.array([len(x) for x in nba]); ok=deg>0
    for it in range(TI):
        for lam in (0.5,-0.53):
            avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(allk,nba)])
            Pw+=lam*(avg-Pw)
    # Ärmel und Flanken zusätzlich glätten: TRELLIS-Knitter erzeugen dort satinartige Streiflichter
    SI=int(os.environ.get('OV_SLEEVE_IT','40'))
    if SI:
        ax=np.abs(Pw[:,0]); ws=np.clip((ax-0.20)/0.08,0,1); ws=ws*ws*(3-2*ws)
        for it in range(SI):
            for lam in (0.5,-0.53):
                avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(allk,nba)])
                Pw+=lam*ws[:,None]*(avg-Pw)
        print('Ärmel/Flanken geglättet',SI,'Punkte',int((ws>0.5).sum()))
    # Kragen flacher: Bereich oberhalb der Schulterlinie in der Höhe stauchen (Katalog: flacher Rundhals)
    CK=float(os.environ.get('OV_COLLAR_K','0.65'))
    if CK<1:
        zmx,zmn=Pw[:,2].max(),Pw[:,2].min(); Hh=zmx-zmn; zc=zmx-0.040*Hh
        wx=np.clip((0.14*Hh/1.08-np.abs(Pw[:,0]))/(0.03*Hh/1.08),0,1)
        up=np.clip(Pw[:,2]-zc,0,None); Pw[:,2]-=wx*up*(1-CK)
        print('Kragen gestaucht',CK,'Punkte',int(((up>0)&(wx>0)).sum()))
    for k in allk:
        co=Wi@__import__('mathutils').Vector(Pw[k])
        for v in G[k]: v.co=co
    print('Taubin',TI)
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)); acc={}
for f in bm.faces:
    for v in f.verts: acc[key(v)]=acc.get(key(v),Vector((0,0,0)))+f.normal*f.calc_area()
vn=[acc[key(v)].normalized()[:] for v in bm.verts]
bm.to_mesh(ob.data)
for p in ob.data.polygons: p.use_smooth=True
ob.data.normals_split_custom_set_from_vertices(vn)
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
print('sweater.glb', len(vn))
