# Druckzone glätten (Taubin, ohne Schrumpfen): bedruckter Stoff ist steifer und wirft keine scharfen Knicke
import bpy, bmesh, numpy as np, collections
import os; D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater_orig.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=ob.data; W=np.load(D+'prw.npy'); N=W.shape[0]
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
uvl=bm.loops.layers.uv.active
wv=np.zeros(len(bm.verts))
for f in bm.faces:
    for l in f.loops:
        u,v=l[uvl].uv; x=min(max(int(u*N),0),N-1); y=min(max(int((1-v)*N),0),N-1)
        wv[l.vert.index]=max(wv[l.vert.index],W[y,x])
# UV-Nähte: gleiche Position = gleicher Punkt
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5))
grp={}
for v in bm.verts: grp.setdefault(key(v),[]).append(v)
G=list(grp.values()); gid={v.index:i for i,g in enumerate(G) for v in g}
gw=np.array([max(wv[v.index] for v in g) for g in G])
# Zone 2: zwei Schlitze unten am Rücken (TRELLIS-Fehler) glätten
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
Pc=np.array([g[0].co[:] for g in G])
# glTF-Import: Blender Z oben, -Y vorn wie in V.npy? -> Achsen prüfen über Weltmatrix
M=np.array(ob.matrix_world); Pw=(np.c_[Pc,np.ones(len(Pc))]@M.T)[:,:3]
bz=sstep(0.03,0.08,Pw[:,1])*sstep(-0.47,-0.44,Pw[:,2])*(1-sstep(-0.31,-0.28,Pw[:,2]))*sstep(0.02,0.05,np.abs(Pw[:,0]))*(1-sstep(0.23,0.26,np.abs(Pw[:,0])))
print('Rueckenzone Punkte',int((bz>0.02).sum()))
gw=np.maximum(gw,bz)
# Navy: Rückendruck-Zone (senkrechter Schriftzug) glatt wie bedruckter Stoff
bp=sstep(0.0,0.04,Pw[:,1])*(1-sstep(0.12,0.16,np.abs(Pw[:,0])))*sstep(-0.40,-0.34,Pw[:,2])*(1-sstep(0.36,0.40,Pw[:,2]))
print('Rueckendruck-Zone',int((bp>0.02).sum()))
gw=np.maximum(gw,bp)
# Zone 3: Ärmel und Flanken – TRELLIS-Beulen weich ziehen (große Falten bleiben, Taubin)
sl=0.35+0.65*sstep(0.20,0.28,np.abs(Pw[:,0]))
gw=np.maximum(gw,sl)
# Zone 4: Kerbe/Achselfalte zwischen Ärmel und Rumpf (Hüfthöhe) kräftig glätten
nz4=sstep(0.24,0.26,np.abs(Pw[:,0]))*(1-sstep(0.34,0.36,np.abs(Pw[:,0])))*sstep(-0.40,-0.37,Pw[:,2])*(1-sstep(-0.18,-0.15,Pw[:,2]))
gw=np.maximum(gw,nz4)
gnb=[set() for _ in G]
for e in bm.edges:
    a,b=gid[e.verts[0].index],gid[e.verts[1].index]
    if a!=b: gnb[a].add(b); gnb[b].add(a)
# echter Rand (Saum, Bündchen, Halsloch): Kante nur an einer Fläche, auch nach Verschweißen
ecount={}
for e in bm.edges:
    k=tuple(sorted((gid[e.verts[0].index],gid[e.verts[1].index]))); ecount[k]=ecount.get(k,0)+len(e.link_faces)
rand=set(i for k,c in ecount.items() if c<2 for i in k)
act=[i for i in range(len(G)) if gw[i]>0.02 and i not in rand]
print('geglaettete Punkte',len(act),'Nahtgruppen',sum(1 for g in G if len(g)>1))
P=np.array([G[i][0].co[:] for i in range(len(G))])
for it in range(60):
    for lam in (0.5,-0.53):
        Pn=P.copy()
        for i in act:
            nb=list(gnb[i])
            if nb: Pn[i]=P[i]+(P[nb].mean(0)-P[i])*lam*gw[i]
        P=Pn
for i in act:
    for v in G[i]: v.co=P[i]
# Ärmel: Ballon am Ellbogen abbauen, gleichmäßig zum Bündchen verjüngen (nur Außenseite |x|>0.30)
Pw2=np.array([(np.array(M)@np.r_[g[0].co[:],1])[:3] for g in G])
zb_=np.arange(0.26,-0.53,-0.02); prof=[]
for z0 in zb_:
    m=np.abs(Pw2[:,2]-z0)<0.012
    prof.append(np.abs(Pw2[m,0]).max() if m.any() else 0.3)
prof=np.array(prof)
tgt=np.interp(zb_,[-0.50,0.0,0.26],[0.338,0.343,0.348])  # Oberarm schlanker
kk=np.clip((tgt-0.30)/np.maximum(prof-0.30,1e-3),0.45,1.0)
kk=np.convolve(np.pad(kk,3,mode='edge'),np.ones(7)/7,'valid')
cntS=0
for gi,g in enumerate(G):
    w=Pw2[gi]; ax=abs(w[0])
    if ax<=0.30: continue
    k=np.interp(w[2],zb_[::-1],kk[::-1])
    if k>=0.999: continue
    w2=w.copy(); w2[0]=np.sign(w[0])*(0.30+(ax-0.30)*k)
    lc=(np.linalg.inv(np.array(M))@np.r_[w2,1])[:3]
    for v in g: v.co=lc
    cntS+=1
print('Aermelpunkte verjuengt',cntS,'min k',kk.min().round(2))
# Zone 6: diagonale Wülste am Oberarm abflachen (Laplace, leicht schrumpfend = schlanker)
P=np.array([g[0].co[:] for g in G]); Pw6=(np.c_[P,np.ones(len(P))]@M.T)[:,:3]
w6=sstep(0.26,0.29,np.abs(Pw6[:,0]))*sstep(-0.22,-0.12,Pw6[:,2])*(1-sstep(0.26,0.32,Pw6[:,2]))
act6=[i for i in np.nonzero(w6>0.01)[0] if i not in rand]
print('Oberarm Punkte',len(act6))
for it in range(30):
    Pn=P.copy()
    for i in act6:
        nb=list(gnb[i])
        if nb: Pn[i]=P[i]+(P[nb].mean(0)-P[i])*0.5*w6[i]
    P=Pn
for i in act6:
    for v in G[i]: v.co=P[i]
# Navy: Rückendruck-Fläche zusätzlich mit Laplace glätten (Taubin lässt Mikro-Knitter stehen, die auf Weiß sichtbar werden)
P=np.array([g[0].co[:] for g in G]); Pb=(np.c_[P,np.ones(len(P))]@M.T)[:,:3]
wb=sstep(0.0,0.04,Pb[:,1])*(1-sstep(0.13,0.17,np.abs(Pb[:,0])))*sstep(-0.40,-0.34,Pb[:,2])*(1-sstep(0.35,0.39,Pb[:,2]))
actb=[i for i in np.nonzero(wb>0.01)[0] if i not in rand]
for it in range(25):
    Pn=P.copy()
    for i in actb:
        nb=list(gnb[i])
        if nb: Pn[i]=P[i]+(P[nb].mean(0)-P[i])*0.5*wb[i]
    P=Pn
for i in actb:
    for v in G[i]: v.co=P[i]
print('Rueckendruck Laplace',len(actb))
# Zone 5 (nach dem Verjüngen): Kerbe im Ärmel bei Welt (-0.302,-0.08,-0.30) lokal ausbügeln
P=np.array([g[0].co[:] for g in G])
Pw5=(np.c_[P,np.ones(len(P))]@M.T)[:,:3]
dK=np.linalg.norm(Pw5-np.array([-0.302,-0.080,-0.300]),axis=1)
wK=1-sstep(0.04,0.08,dK)
actK=[i for i in np.nonzero(wK>0.01)[0] if i not in rand]
print('Kerbe Punkte',len(actK))
for it in range(150):
    Pn=P.copy()
    for i in actK:
        nb=list(gnb[i])
        if nb: Pn[i]=P[i]+(P[nb].mean(0)-P[i])*0.7*wK[i]
    P=Pn
for i in actK:
    for v in G[i]: v.co=P[i]
# Kragen: Rippbündchen eines Rundhals-Sweaters steht nur ca. 2-3 cm über der Schulternaht -> oberen Teil sanft stauchen
Minv=np.linalg.inv(M)
cnt=0
for g in G:
    w=(np.array(M)@np.r_[g[0].co[:],1])[:3]
    t=w[2]-0.40
    if t<=0: continue
    r=np.hypot(w[0],w[1]-0.03); hw=1-sstep(0.22,0.30,r)
    if hw<=0: continue
    w2=w.copy(); w2[2]=w[2]-hw*0.7*t*t/(2*0.1)
    lc=(Minv@np.r_[w2,1])[:3]
    for v in g: v.co=lc
    cnt+=1
print('Kragenpunkte gestaucht',cnt)
# Halsöffnung: TRELLIS hat den Hals mit einem flachen Deckel geschlossen -> Deckel entfernen, Innenwand + dunkler Boden
import math, mathutils
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.normal_update(); Mw=mathutils.Matrix(M.tolist()); Mi=Mw.inverted(); R3=Mw.to_3x3()
cap=[]
for f in bm.faces:
    c=Mw@f.calc_center_median(); n=(R3@f.normal).normalized()
    if n.z>0.80 and c.z>0.40 and (c.x/0.105)**2+((c.y-0.006)/0.072)**2<1.0: cap.append(f)
print('Deckelflaechen',len(cap))
bmesh.ops.delete(bm, geom=cap, context='FACES')
# Einschnürungen der Halskante (Punkte mit 4 Randkanten) entfernen: angrenzende Flächen mit wegnehmen
for _ in range(6):
    pin=[v for v in bm.verts if (Mw@v.co).z>0.38 and sum(1 for e in v.link_edges if e.is_boundary)>2]
    # auch Zacken: Flächen mit 2+ Randkanten
    spk=[f for f in bm.faces if (Mw@f.calc_center_median()).z>0.38 and sum(1 for e in f.edges if e.is_boundary)>=2]
    if not pin and not spk: break
    dl=set(spk)|{f for v in pin for f in v.link_faces}
    bmesh.ops.delete(bm, geom=list(dl), context='FACES')
    lone=[v for v in bm.verts if not v.link_faces]
    if lone: bmesh.ops.delete(bm, geom=lone, context='VERTS')
    print('Einschnuerung entfernt',len(pin),'Zacken',len(spk))
bnd=[e for e in bm.edges if e.is_boundary and (Mw@((e.verts[0].co+e.verts[1].co)/2)).z>0.38]
print('Randkanten Hals',len(bnd), 'Randkanten gesamt',sum(1 for e in bm.edges if e.is_boundary))
# Kante der Halsöffnung glätten (ruhige, gleichmäßige Kante statt Dreieckszacken)
for it in range(12):
    newp={}
    for e in bnd:
        for v in e.verts:
            nb=[ee.other_vert(v) for ee in v.link_edges if ee.is_boundary]
            if len(nb)==2: newp[v]=v.co*0.5+(nb[0].co+nb[1].co)*0.25
    for v,c in newp.items(): v.co=c
# Kante auf ein sauberes Oval setzen (keine Ecke, keine Stufe)
bv=list({v for e in bnd for v in e.verts})
BW=np.array([(Mw@v.co)[:] for v in bv])
cx,cy=BW[:,0].mean(),BW[:,1].mean()
ea=np.sqrt(2*np.var(BW[:,0]-cx)); eb=np.sqrt(2*np.var(BW[:,1]-cy))
# Kantenpunkte in Umlaufreihenfolge gleichmäßig auf das Oval setzen (keine Überkreuzung)
adj={v:[ee.other_vert(v) for ee in v.link_edges if ee in set(bnd)] for v in bv}
loops=[]; seen=set()
for s0 in bv:
    if s0 in seen: continue
    lp=[s0]; seen.add(s0); prev=None; cur_=s0
    while True:
        nx=[n for n in adj[cur_] if n is not prev and n not in seen]
        if not nx: break
        prev,cur_=cur_,nx[0]; lp.append(cur_); seen.add(cur_)
    loops.append(lp)
print('Halskanten-Schleifen',[len(l) for l in loops],'Grade',sorted(collections.Counter(len(a) for a in adj.values()).items()))
lp=max(loops,key=len)
LW=np.array([(Mw@v.co)[:] for v in lp])
seg=np.linalg.norm(np.roll(LW,-1,0)-LW,axis=1); sc_=np.r_[0,np.cumsum(seg)[:-1]]/seg.sum()
ph0=[math.atan2((w[1]-cy)/eb,(w[0]-cx)/ea) for w in LW]
dph=np.unwrap(ph0); sgn=1 if dph[-1]>dph[0] else -1
zz=LW[:,2].copy()
for _ in range(30): zz=0.5*zz+0.25*(np.roll(zz,1)+np.roll(zz,-1))
for i,v in enumerate(lp):
    ph=ph0[0]+sgn*2*math.pi*sc_[i]
    v.co=Mi@mathutils.Vector((cx+ea*math.cos(ph),cy+eb*math.sin(ph),zz[i]))
# Stoff am Bündchenring nach dem Runden entspannen (Kante bleibt fest)
bset=set(bv); BWn=np.array([(Mw@v.co)[:] for v in bv])
ring=[v for v in bm.verts if v not in bset and np.min(np.linalg.norm(BWn-np.array((Mw@v.co)[:]),axis=1))<0.04]
for it in range(20):
    newp={}
    for v in ring:
        nb=[e.other_vert(v) for e in v.link_edges]
        if nb: newp[v]=v.co*0.5+sum((n.co for n in nb),v.co*0)/len(nb)*0.5
    for v,c in newp.items(): v.co=c
print('Ringpunkte entspannt',len(ring))
# Kleine Stufe im Rückenstoff unter dem Kragen (Raycast: Welt 0.0625/0.102/0.435) ausbügeln
P2=mathutils.Vector((0.0625,0.102,0.435))
loc=[v for v in bm.verts if v not in bset and not v.is_boundary and ((Mw@v.co)-P2).length<0.045]
wl={v:1-min(max(((((Mw@v.co)-P2).length)-0.02)/0.025,0),1) for v in loc}
for it in range(40):
    newp={}
    for v in loc:
        nb=[e.other_vert(v) for e in v.link_edges]
        if nb: newp[v]=v.co+(sum((n.co for n in nb),v.co*0)/len(nb)-v.co)*0.6*wl[v]
    for v,c in newp.items(): v.co=c
print('Rueckenstufe Punkte',len(loc))
print('Oval Halbachsen',round(ea,3),round(eb,3),'Mitte',round(cx,3),round(cy,3))
uvl=bm.loops.layers.uv.active
U0,U1=374/2048,470/2048; VT=1-2/2048; VB=1-70/2048; VF=1-88/2048
def th(v):
    w=Mw@v.co; return (math.atan2(w.y-0.005,w.x)+math.pi)/(2*math.pi)
rings=[]
cur=bnd
for k,(dz,sc) in enumerate(((0.030,0.86),(0.025,0.86))):
    r=bmesh.ops.extrude_edge_only(bm, edges=cur)
    nv=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)]
    ne=[g for g in r['geom'] if isinstance(g,bmesh.types.BMEdge) and g.is_boundary]
    for v in nv:
        w=Mw@v.co; w.x=cx+(w.x-cx)*sc; w.y=cy+(w.y-cy)*sc; w.z-=dz; v.co=Mi@w
    rings.append(set(r['geom'])); cur=ne
fill=bmesh.ops.holes_fill(bm, edges=cur, sides=0)
bm.normal_update()
# UVs der neuen Flächen in die freie Texturecke
zt=max((Mw@e.verts[0].co).z for e in bnd)
newf=set()
for rg in rings: newf|={g for g in rg if isinstance(g,bmesh.types.BMFace)}
for f in newf:
    ts=[th(l.vert) for l in f.loops]
    if max(ts)-min(ts)>0.5: ts=[t if t>0.5 else t+1 for t in ts]
    for l,t in zip(f.loops,ts):
        dz=(Mw@l.vert.co).z
        # Tiefe relativ: 0 oben an der Kante, 1 unten
        fr=min(max((zt+0.005-dz)/0.07,0),1)
        l[uvl].uv=(U0+(U1-U0)*min(t,1.0), VT-(VT-VB)*fr)
for f in fill['faces']:
    for l in f.loops: l[uvl].uv=((U0+U1)/2, VF)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.normal_update()
flip=[]
for f in newf:
    w=Mw@f.calc_center_median(); n=R3@f.normal
    if n.x*(cx-w.x)+n.y*(cy-w.y)<0: flip.append(f)
for f in fill['faces']:
    if (R3@f.normal).z<0: flip.append(f)
if flip: bmesh.ops.reverse_faces(bm, faces=flip)
print('Innenwand-Normalen gedreht',len(flip))
for f in bm.faces: f.smooth=True
print('neue Flaechen',len(newf),'Boden',len(fill['faces']))
bm.to_mesh(me); bm.free()
me.shade_smooth()
# Schnitt des Navy-Sweaters laut Katalog kastiger: Silhouetten-Fit ergab Breite/Höhe 1.32x des TRELLIS-Rumpfs
from mathutils import Matrix
SX,SZ=1.25,0.95
S=Matrix.Diagonal((SX,1.0,SZ,1.0)); me.transform(ob.matrix_world.inverted()@S@ob.matrix_world)
print('Skalierung x',SX,'z',SZ)
# Schulter weicher und tiefer (Katalog: fällt rund in den Ärmel ab, keine Polster-Ecke)
def _s(a,b,t): t=min(max((t-a)/(b-a),0.0),1.0); return t*t*(3-2*t)
Mw=ob.matrix_world; Mi=Mw.inverted(); n_=0
for v in me.vertices:
    w=Mw@v.co; ax=abs(w.x)
    dz=0.025*_s(0.20,0.40,ax)*_s(0.12,0.32,w.z); dx=0.025*_s(0.30,0.42,ax)*_s(0.22,0.40,w.z)
    if dz>0 or dx>0: n_+=1
    w.z-=dz; w.x-=dx*(1 if w.x>0 else -1); v.co=Mi@w
print('Schulter abgesenkt',n_)
print('verts',len(me.vertices))
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb', export_format='GLB', export_image_format='AUTO')
print('ok')
