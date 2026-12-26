# Bund und Ärmelbündchen als saubere Rippenflächen neu, Ärmel mit Stauchfalten und Überhang, neue Kordeln/Ösen auf der Kapuze.
import bpy,bmesh,os,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d,gaussian_filter
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'; E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data; MW=ob.matrix_world.copy(); MI=MW.inverted()
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
if me.has_custom_normals:
    bpy.context.view_layer.objects.active=ob; ob.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
bm=bmesh.new(); bm.from_mesh(me); bm.transform(MW); bm.faces.ensure_lookup_table()
# Brust verbreitern: die Achselfalte lag vorn bei x 0.212, im Katalogfoto bei 0.250 (sonst läuft der Druck in die Falte)
CW=E('BT_CHEST',0.036); x0_,xc_,x1_=0.125,0.212,0.360
from scipy.interpolate import PchipInterpolator
wm=PchipInterpolator([0,x0_-0.03,x0_,xc_,xc_+0.03,x1_,x1_+0.03,1],[0,x0_-0.03,x0_,xc_+CW,xc_+0.03+CW*0.80,x1_,x1_+0.03,1])
for v in bm.verts:
    x,y,z=v.co
    w=float(ss(-0.22,-0.05,z)*(1-ss(0.20,0.28,z))*(1-ss(0.00,0.09,y))); ax=abs(x)
    if w>0 and x0_-0.03<ax<x1_: v.co.x=math.copysign(ax+w*(float(wm(ax))-ax),x)
ZH=-0.398; ZC=-0.412      # Ansatz Bund / Bündchen
# --- Inseln unterhalb z=-0.30: Rumpf, Ärmel links/rechts (über Position verschweißt)
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5))
def islands(zc):
    kf={}; low=[f for f in bm.faces if max(v.co.z for v in f.verts)<zc]
    for f in low:
        for v in f.verts: kf.setdefault(key(v),[]).append(f)
    seen=set(); isl=[]
    for f0 in low:
        if f0 in seen: continue
        st=[f0]; seen.add(f0); c=[]
        while st:
            f=st.pop(); c.append(f)
            for v in f.verts:
                for g in kf[key(v)]:
                    if g not in seen: seen.add(g); st.append(g)
        isl.append(c)
    return isl
for ZT in np.arange(-0.24,-0.385,-0.01):
    isl=islands(ZT); bg=[c for c in isl if len(c)>150]; xs_=[np.mean([f.calc_center_median().x for f in c]) for c in bg]
    if any(q>.15 for q in xs_) and any(q<-.15 for q in xs_): break
print('Trennhöhe %.3f'%ZT,[len(c) for c in bg])
isl.sort(key=len,reverse=True); P={}
for c in isl:
    cx=np.mean([f.calc_center_median().x for f in c]); nm='rumpf' if abs(cx)<0.1 else ('R' if cx>0 else 'L')
    print('Insel',nm,len(c),'x %.2f'%cx,'z min %.3f'%min(v.co.z for f in c for v in f.verts)); P.setdefault(nm,[]).extend(c)
def tree(fs):
    vi={}; vs=[]; ps=[]
    for f in fs:
        p=[]
        for v in f.verts:
            if v not in vi: vi[v]=len(vs); vs.append(v.co[:])
            p.append(vi[v])
        ps.append(p)
    return BVHTree.FromPolygons(vs,ps),np.array(vs)
NA=360; th=np.linspace(0,2*np.pi,NA,endpoint=False); sec={}
for nm in ('rumpf','R','L'):
    t,vs=tree(P[nm]); zmin=vs[:,2].min(); rows=[]
    for z in np.arange(ZT-0.012,zmin+0.018,-0.006):
        m=np.abs(vs[:,2]-z)<0.012; q=vs[m]; c=np.array([(q[:,0].min()+q[:,0].max())/2,(q[:,1].min()+q[:,1].max())/2]); r=np.full(NA,np.nan)
        for k,a in enumerate(th):
            d=Vector((math.cos(a),math.sin(a),0)); h=t.ray_cast(Vector((c[0],c[1],z))+d*0.6,-d,0.6)
            if h[0]: r[k]=0.6-h[3]
        ok=~np.isnan(r); r=np.interp(np.arange(NA),np.where(ok)[0],r[ok],period=NA); rows.append((z,c,r))
    sec[nm]=(np.array([a[0] for a in rows]),np.array([a[1] for a in rows]),np.array([a[2] for a in rows]),zmin)
    print(nm,'zmin %.3f'%zmin,'Mitte',rows[-1][1].round(3),'r',rows[-1][2].min().round(3),rows[-1][2].max().round(3))
def at(nm,z,sm):
    Z,C,Rr,_=sec[nm]; w=np.exp(-((Z-z)/0.018)**2); w/=w.sum(); return w@C,gaussian_filter1d(w@Rr,sm,mode='wrap')
# --- Schnitt: unterhalb des Ansatzes alles weg (sauber an der Ebene getrennt)
geomR=set(P['rumpf']); 
def cutpart(fs,z):
    fs=[f for f in fs if f.is_valid]; g=set(fs)
    for f in fs: g.update(f.edges); g.update(f.verts)
    r=bmesh.ops.bisect_plane(bm,geom=list(g),plane_co=(0,0,z),plane_no=(0,0,1),clear_inner=True)
cutpart(P['rumpf'],ZH); cutpart(P['R'],ZC); cutpart(P['L'],ZC)
# --- Ärmel feiner unterteilen, Stauchfalten + Überhang
bm.verts.ensure_lookup_table()
def slv(f): c=f.calc_center_median(); return c.z<0.10 and abs(c.x)>0.235+0.02*max(0,min(1,(c.z+0.05)/0.15))
sf=[f for f in bm.faces if slv(f)]; ed=set(e for f in sf for e in f.edges)
bmesh.ops.subdivide_edges(bm,edges=list(ed),cuts=1,use_grid_fill=True); bm.normal_update()
hf=[f for f in bm.faces if f.calc_center_median().z<-0.335 and abs(f.calc_center_median().x)<0.275]; bmesh.ops.subdivide_edges(bm,edges=list(set(e for f in hf for e in f.edges)),cuts=1,use_grid_fill=True); bm.normal_update()
ax={}
for s,nm in ((1,'R'),(-1,'L')):
    vs=np.array([v.co[:] for v in bm.verts if v.co.x*s>0.235 and v.co.z<0.12]); zz=np.arange(-0.41,0.121,0.01)
    C=np.array([[np.median([vs[m][:,0].min(),vs[m][:,0].max()]),(vs[m][:,1].min()+vs[m][:,1].max())/2] if (m:=np.abs(vs[:,2]-z)<0.012).any() else [np.nan]*2 for z in zz]); ax[s]=(zz,gaussian_filter1d(C,3,axis=0,mode='nearest'))
acc={}
for f in bm.faces:
    n=f.normal*f.calc_area()
    for v in f.verts: k=key(v); acc[k]=acc.get(k,Vector((0,0,0)))+n
# Ärmelgrund erst glätten (harte Alt-Falten), dann neue Falten
lab={}
for c in islands(ZT-0.002):
    q=np.mean([f.calc_center_median().x for f in c]); w_='T' if abs(q)<0.15 else 'S'
    for f in c:
        for v in f.verts: lab[v]=w_
g2={}
for v in bm.verts:
    if (v.co.z<0.12 and abs(v.co.x)>0.22) or v.co.z<-0.32: g2.setdefault(key(v),[]).append(v)
G2=list(g2.values()); gi={v:i for i,g in enumerate(G2) for v in g}; Pq=np.array([g[0].co[:] for g in G2]); nb=[set() for _ in G2]; rim=set()
for e in bm.edges:
    a,b=e.verts
    if a in gi and b in gi and gi[a]!=gi[b]: nb[gi[a]].add(gi[b]); nb[gi[b]].add(gi[a])
    elif (a in gi)!=(b in gi): rim.add(gi[a] if a in gi else gi[b])
wq=ss(0.235,0.255,np.abs(Pq[:,0]))*(1-ss(0.02,0.10,Pq[:,2]))*ss(ZC+0.0005,ZC+0.004,Pq[:,2]); wq=np.maximum(wq,0.8*(np.abs(Pq[:,0])<0.27)*(1-ss(-0.365,-0.335,Pq[:,2]))*ss(ZH+0.0005,ZH+0.004,Pq[:,2])); ac=np.array([i for i in range(len(G2)) if wq[i]>0.02 and i not in rim]); NB=[np.array(list(nb[i])) for i in ac]
for _ in range(int(E('BT_IT','60'))):
    for lam in (0.5,-0.52): mn=np.array([Pq[q].mean(0) for q in NB]); Pq[ac]+=(mn-Pq[ac])*(lam*wq[ac])[:,None]
for i in ac:
    for v in G2[i]: v.co=Pq[i]
bm.normal_update(); acc={}
for f in bm.faces:
    n=f.normal*f.calc_area()
    for v in f.verts: k=key(v); acc[k]=acc.get(k,Vector((0,0,0)))+n
nv={v:acc[key(v)] for v in bm.verts if key(v) in acc}
AMP=E('BT_AMP','0.0095'); mv=[]
from scipy.ndimage import map_coordinates
FH=np.load(D+'folds.npy'); FA=E('BT_FRONT','1.25')
def ffold(x,z): return FA*float(map_coordinates(FH,[[(489-915*(z+0.007))*2],[(532+938*x)*2]],order=1,mode='nearest')[0])
# Bauch: alte Taschenwulst der TRELLIS-Form glätten, dafür die weichen Falten aus dem Foto
gx_=np.arange(-0.25,0.2501,0.005); gz_=np.arange(-0.40,0.02,0.005)
bv=BVHTree.FromBMesh(bm); GY=np.full((len(gz_),len(gx_)),np.nan)
for i,zq in enumerate(gz_):
    for j,xq in enumerate(gx_):
        hh=bv.ray_cast(Vector((xq,-1,zq)),Vector((0,1,0)))
        if hh[0] is not None and hh[0].y<-0.03: GY[i,j]=hh[0].y
ok=~np.isnan(GY); g0=np.where(ok,GY,0); sg_=(4.5,4.5); GB=gaussian_filter(g0,sg_)/np.maximum(gaussian_filter(ok.astype(float),sg_),1e-3); print('Bauchfläche Lücken',int((~ok).sum()))
smp=lambda A,x,z: float(map_coordinates(A,[[(z+0.40)/0.005],[(x+0.25)/0.005]],order=1,mode='nearest')[0]); g0=np.where(ok,GY,GB)
for v in bm.verts:
    x,y,z=v.co
    if y>-0.03 or abs(x)>0.236 or lab.get(v)=='S' or z>-0.03 or z<ZH+0.0005: continue
    y0=smp(g0,x,z)
    if abs(y-y0)>0.030: continue
    w=float((1-ss(0.205,0.235,abs(x)))*(1-ss(-0.09,-0.03,z))*ss(ZH+0.008,ZH+0.035,z)); y1=y+w*(smp(GB,x,z)-y0+(y-y0)*0.15+y0-y); v.co.y=y1-w*ffold(x,z)
def rdg(p,sh): c=0.5+0.5*math.cos(p); return c**sh
def fold(z,a,s):
    # große, schräg laufende Stauchfalten (zwei gegenläufige Scharen, Zickzack wie im Katalog), nach unten dichter
    p=0.4 if s>0 else 2.3; u=z+0.10*z*z*np.sign(z); w1=0.5+0.5*math.sin(a+0.6+p+16*z); 
    h1=rdg(2*math.pi*u/0.098+1.9*math.sin(a+p)+0.45*math.sin(2*a+p),1.8)-0.36
    h2=rdg(2*math.pi*u/0.086-2.1*math.sin(a-0.5+p)+0.4*math.sin(2*a-p)+1.4,1.8)-0.36
    k=0.60+0.40*math.sin(31*z+2.1*p+1.3*math.sin(a))   # unregelmäßige Faltentiefe
    out_=max(0.,math.cos(a)); return (w1*h1+(1-w1)*h2)*1.35*k*(1-0.35*out_)
for v in bm.verts:
    x,y,z=v.co; s=1 if x>0 else -1
    if z>0.10 or abs(x)<0.225 or lab.get(v)=='T': continue
    zz,C=ax[s]; cx,cy=np.interp(z,zz,C[:,0]),np.interp(z,zz,C[:,1]); a=math.atan2(y-cy,(x-cx)*s); n=nv.get(v,Vector((0,0,0)))
    if n.length==0: continue
    n=n.normalized(); w=float((1-ss(-0.06,0.08,z))*ss(0.235,0.262,abs(x))); inw=max(0.,-n.x*s)
    wf=float(ss(0.10,0.60,-n.y)); w2=float((1-ss(-0.01,0.03,z))*ss(0.232,0.250,abs(x)))
    h=AMP*fold(z,a,s)*w*(1-0.75*inw)*(1-wf)+wf*w2*ffold(x,z)*float(ss(ZC+0.004,ZC+0.02,z))
    r=math.hypot(x-cx,y-cy); q=(z-ZC)     # Überhang über dem Bündchen, dann eingezogen
    bl=0.0085*math.exp(-((q-0.020)/0.016)**2)*(1-0.5*inw); tuck=float(1-ss(0,0.011,q))
    mv.append((v,n*(h+bl),(cx,cy),tuck))
secT={1:at('R',ZC,22),-1:at('L',ZC,22)}
for v,d,c,tk in mv: 
    v.co+=Vector((d.x,d.y,d.z*0.4))
    if tk>0:   # Kante läuft exakt in das Bündchen
        cc,rr=secT[1 if v.co.x>0 else -1]; dx,dy=v.co.x-cc[0],v.co.y-cc[1]; r=math.hypot(dx,dy); t=np.interp(math.atan2(dy,dx)%(2*math.pi),th,rr,period=2*math.pi)-0.0058
        k=(r*(1-tk)+t*tk)/r; v.co.x=cc[0]+dx*k; v.co.y=cc[1]+dy*k
# Rumpf: weicher Überhang über dem Bund, an der Kante eingezogen
cR,rR=at('rumpf',ZH,14)
for v in bm.verts:
    x,y,z=v.co
    if z>-0.30 or z<ZH-1e-4 or lab.get(v)=='S': continue
    a=math.atan2(y-cR[1],x-cR[0]); r=math.hypot(x-cR[0],y-cR[1]); rr=np.interp(a%(2*math.pi),th,rR,period=2*math.pi)
    if r<rr-0.03 or r>rr+0.020: continue
    q=z-ZH; tk=float(1-ss(0,0.014,q)); r2=(r+0.0045*math.exp(-((q-0.024)/0.018)**2))*(1-tk)+(rr-0.0078)*tk; v.co.x=cR[0]+math.cos(a)*r2; v.co.y=cR[1]+math.sin(a)*r2
bm.transform(MI); bm.to_mesh(me); bm.free()
# --- neue Rippenflächen
objs=[ob]; meta={}
def band(nm,z0,z1,rect,shr,sm,lift):
    NU=220 if nm=='rumpf' else 80; tt=np.linspace(0,2*np.pi,NU+1); cT,rT=at(nm,z0,sm); cB,rB=at(nm,max(z1,sec[nm][0].min()),sm)
    rows=[]; H=z0-z1; e=0.0045
    pr=[(-0.014,-0.012),(-0.004,-0.004)]+[(t*H,0) for t in np.linspace(0.02,1-e/H,14)]+[(H-e*0.3,-e*0.3),(H,-e),(H-e*0.3,-e*1.8),(H-e*1.5,-e*2.2),(H-0.025,-e*2.4),(H-0.055,-e*2.6)]
    for (d,o) in pr:
        t=np.clip(d/H,0,1); c=cT*(1-t)+cB*t; r=np.interp(tt%(2*np.pi),th,rT*(1-t)+rB*t,period=2*np.pi); r=r-shr*(1-0.25*math.sin(math.pi*t))+o
        zz=z0-d+lift(tt,t); rows.append(np.c_[c[0]+np.cos(tt)*r,c[1]+np.sin(tt)*r,zz])
    Q=np.array(rows).transpose(1,0,2); Q[-1]=Q[0]; n,m=Q.shape[:2]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[0],axis=0),axis=1))]; per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[:,8],axis=0),axis=1))]
    u=rect[0]+(rect[2]-rect[0])*s/s[-1]; v=rect[1]+(rect[3]-rect[1])*per/per[-1]
    fc=[]; fu=[]
    for i in range(n-1):
        for j in range(m-1): fc.append((i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j)); fu.append([(u[j],v[i]),(u[j+1],v[i]),(u[j+1],v[i+1]),(u[j],v[i+1])])
    a,b,c_,d_=[Q.reshape(-1,3)[k] for k in fc[5]]; nrm=np.cross(b-a,d_-a); ce=np.array([*cT,0])
    if nrm[:2]@(a-ce)[:2]<0: fc=[f[::-1] for f in fc]; fu=[f[::-1] for f in fu]
    vs=(np.c_[Q.reshape(-1,3),np.ones(n*m)]@np.array(MI).T)[:,:3]; sm_=bpy.data.meshes.new(nm); sm_.from_pydata(vs.tolist(),[],fc)
    l=sm_.uv_layers.new(name=me.uv_layers.active.name); l.data.foreach_set('uv',np.array(fu,np.float32).ravel()); sm_.materials.append(ob.active_material)
    o_=bpy.data.objects.new(nm,sm_); o_.matrix_world=MW; bpy.context.scene.collection.objects.link(o_); objs.append(o_)
    sB=s[np.array([k for k,(d,_) in enumerate(pr) if d>=0][0])]; meta[nm+'_rect']=np.array(rect); meta[nm+'_len']=np.array([s[-1],per[-1],sB,s[-6]]); print('Band',nm,'Umfang %.3f Höhe %.3f'%(per[-1],H),'Flächen',len(fc))
sag=lambda tt,t: 0.004*t*np.cos(2*tt)*1.0-0.002*t
band('rumpf',ZH+0.002,-0.488,(0.812,0.010,0.872,0.560),0.0065,14,sag)
for s,nm in ((1,'R'),(-1,'L')): band(nm,ZC+0.002,max(sec[nm][3]+0.004,-0.506),(0.885 if s>0 else 0.945,0.010,0.935 if s>0 else 0.995,0.170),0.0045,22,lambda tt,t:0*tt)
np.savez(D+'trim.npz',**meta)
def weld(ms):
    acc={}; kk=lambda c:(round(c.x,5),round(c.y,5),round(c.z,5))
    for m in ms:
        m.update()
        for f_ in m.polygons:
            f_.use_smooth=True; n=f_.normal*f_.area
            for vi in f_.vertices: k_=kk(m.vertices[vi].co); acc[k_]=acc.get(k_,Vector((0,0,0)))+n
    for m in ms: m.normals_split_custom_set_from_vertices([acc[kk(v.co)].normalized() if kk(v.co) in acc and acc[kk(v.co)].length>0 else v.normal for v in m.vertices])
weld([me]); [weld([o.data]) for o in objs[1:]]
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active=ob; bpy.ops.object.join()
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB',use_selection=True); print('Rumpf/Ärmel fertig, Flächen',len(me.polygons))
# --- Kordeln, Ösen, Endstücke
bw=bmesh.new(); bw.from_mesh(ob.data); bw.transform(ob.matrix_world); bvh=BVHTree.FromBMesh(bw)
def ray(x,z):
    h=bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0))); return h[0],h[1]
fab=np.array([32,37,57])/255.   # Kordelfarbe Katalog
lin=np.where(fab<=0.04045,fab/12.92,((fab+0.055)/1.055)**2.4)
W=np.zeros((32,32,4),np.float32); yy,xx=np.mgrid[0:32,0:32]; br=0.5+0.5*np.where(xx<16,np.sin(2*np.pi*(yy+xx)/16),np.sin(2*np.pi*(yy-xx)/16)); W[...,:3]=(np.clip(fab/1.10*(0.72+0.42*br[...,None]),0,1)); W[...,3]=1
wi=bpy.data.images.new('kordel',32,32); wi.pixels=W.ravel().tolist(); wi.pack()
def mat(name,col,metal,rough,img=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    if img: t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=img; m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(*col,1)
    if metal<.5: b.inputs['Specular IOR Level'].default_value=0.0
    return m
mC=mat('Kordel',None,0,1,wi); mM=mat('Metall',(0.40,0.41,0.43),1.0,0.34); mD=mat('Loch',(0.004,0.005,0.010),0,1)
parts=[]
def tube(P,R,mt,rep,caps=True,flat=1.0):
    P=np.array(P); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); Xa=np.array([1.,0,0]); M=14; Rr=np.full(n,R) if np.isscalar(R) else np.array(R)
    vs=[]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for i in range(n):
        a=Xa-T[i]*(Xa@T[i]); a/=np.linalg.norm(a); b=np.cross(T[i],a)
        for k in range(M): t=2*np.pi*k/M; vs.append(P[i]+a*math.cos(t)*Rr[i]+b*math.sin(t)*Rr[i]*flat)
    fc=[]; fu=[]
    for i in range(n-1):
        for k in range(M):
            k2=(k+1)%M; fc.append((i*M+k,i*M+k2,(i+1)*M+k2,(i+1)*M+k)); fu.append([(k/M*2,L[i]*rep),((k+1)/M*2,L[i]*rep),((k+1)/M*2,L[i+1]*rep),(k/M*2,L[i+1]*rep)])
    if caps: fc+= [tuple(range(M))[::-1],tuple(range((n-1)*M,n*M))]; fu+=[[(0,0)]*M]*2
    a,b,c=np.array(vs)[list(fc[0][:3])]
    if np.cross(b-a,c-a)@(a-P[0])<0: fc=[f[::-1] for f in fc]; fu=[f[::-1] for f in fu]
    m=bpy.data.meshes.new('k'); m.from_pydata([tuple(v) for v in vs],[],fc); l=m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([q for f in fu for q in f],np.float32).ravel()); m.materials.append(mt)
    for p in m.polygons: p.use_smooth=True
    o=bpy.data.objects.new('k',m); bpy.context.scene.collection.objects.link(o); parts.append(o)
Rk=0.0046; XE,ZE=0.0565,0.3385
for s in (-1,1):
    p,n=ray(s*XE,ZE); n=Vector((n.x,min(n.y,-0.5),n.z)).normalized(); print('Öse',s,[round(q,3) for q in p],'n',[round(q,2) for q in n])
    q=n.to_track_quat('Z','Y')
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0066,minor_radius=0.0021,major_segments=32,minor_segments=10,location=p+n*0.0008,rotation=q.to_euler()); o=bpy.context.active_object; o.scale=(1,1,.7); o.data.materials.append(mM); parts.append(o)
    bpy.ops.mesh.primitive_circle_add(vertices=24,radius=0.0060,fill_type='NGON',location=p+n*0.0009,rotation=q.to_euler()); o=bpy.context.active_object; o.data.materials.append(mD); parts.append(o)
    zs=np.linspace(ZE-0.010,0.022,56); xs=s*np.interp(zs,[0.022,0.15,0.27,0.31,ZE],[0.0455,0.0465,0.0480,0.0525,XE]); ys=np.array([ray(x,z)[0].y for x,z in zip(xs,zs)])-Rk*0.92
    from scipy.signal import savgol_filter
    for _ in range(4): ys=np.minimum(ys,np.convolve(np.pad(ys,3,mode='edge'),np.ones(7)/7,'valid'))
    ys=np.minimum(ys,gaussian_filter1d(ys,2,mode='nearest'))
    c0=np.array(p+n*0.0002); st=[c0+np.array(n)*-0.004,c0+np.array(n)*0.0025+np.array([0,0,-.0005]),np.array([s*(XE-.0006),(c0[1]+ys[0])/2-0.0022,ZE-0.0050])]
    Pt=np.vstack([st,np.c_[xs,ys,zs]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Pt,axis=0),axis=1))]
    from scipy.interpolate import PchipInterpolator
    Pt=PchipInterpolator(L,Pt,axis=0)(np.r_[np.linspace(0,L[3],10)[:-1],np.linspace(L[3],L[-1],50)]); Pt[2:-1]=gaussian_filter1d(Pt,1.0,axis=0,mode='nearest')[2:-1]
    tube(Pt,Rk,mC,115)
    e=Pt[-1]; tube([e+[0,0,.0035],e+[0,0,.0025],e,e+[0,0,-.024],e+[0,0,-.0255]],[.0036,.0044,.0044,.0040,.0030],mM,1)
    print('Kordel',s,'x %.3f -> %.3f'%(Pt[0,0],Pt[-1,0]),'y %.3f..%.3f'%(Pt[:,1].min(),Pt[:,1].max()))
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active=parts[0]
for o in parts:
    for p in o.data.polygons: p.use_smooth=True
bpy.ops.export_scene.gltf(filepath=D+'cords.glb',export_format='GLB',use_selection=True); print('cords.glb',len(parts))
