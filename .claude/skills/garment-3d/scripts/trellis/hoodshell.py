# Komplette Kapuze neu konstruiert (statt verformter TRELLIS-Lappen): eine durchgehende Fläche aus Profilspalten.
# Außen: Öffnungsrand -> Beutel -> U-Unterkante bzw. vorn gekreuztes V. Innen: Rand -> Mulde -> innerer Kragen -> Nackennaht -> dunkle Tiefe.
# Maße aus den Katalogfotos (Folie 7, vorn und hinten). Die alte Kapuze wird gelöscht. Zwei UV-Inseln, Atlas 2816.
import bpy,os,math,numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from scipy.interpolate import PchipInterpolator
D=os.environ.get('GARMENT_WORK','.').rstrip('/')+'/'
E=lambda k,d: float(os.environ.get(k,d))
CY=0.05; PH=88
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D+'sweater.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=ob.data; M=np.array(ob.matrix_world); Mi=np.linalg.inv(M)
V=np.array([v.co for v in me.vertices]); V=(np.c_[V,np.ones(len(V))]@M.T)[:,:3]
me.calc_loop_triangles(); T=np.array([t.vertices[:] for t in me.loop_triangles])
# --- Schnitte des alten Netzes je Winkel (0 = hinten, 90 = +x, 180 = vorn)
A=V[T]-np.array([0,CY,0])
def cut(ph):
    a=math.radians(ph); dr=np.array([math.sin(a),math.cos(a),0]); n=np.array([math.cos(a),-math.sin(a),0])
    s=A@n; m=(s.min(1)<0)&(s.max(1)>0); out=[]
    for tri,ss_ in zip(A[m],s[m]):
        p=[]
        for i in range(3):
            j=(i+1)%3
            if (ss_[i]<0)!=(ss_[j]<0): t=ss_[i]/(ss_[i]-ss_[j]); q=tri[i]+t*(tri[j]-tri[i]); p.append((q@dr,q[2]))
        if len(p)==2 and max(p[0][0],p[1][0])>0.03: out.append(p)
    return np.array(out)
def rout(seg,z):
    lo=seg[:,:,1].min(1); hi=seg[:,:,1].max(1); m=(lo<=z)&(hi>z)
    if not m.any(): return np.nan
    s=seg[m]; t=(z-s[:,0,1])/(s[:,1,1]-s[:,0,1]+1e-12); return (s[:,0,0]+t*(s[:,1,0]-s[:,0,0])).max()

from mathutils.bvhtree import BVHTree
from mathutils import Vector
bvh=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(int(a) for a in t) for t in T])
ss0=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
PC=PchipInterpolator
def bez(p,n):
    t=np.linspace(0,1,n)[:,None]; p=np.array(p); return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
def res(P,n):   # Polylinie gleichmäßig nach Bogenlänge
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.linspace(0,L[-1],n); return np.c_[tuple(np.interp(q,L,P[:,k]) for k in range(3))]
def crv(P,n):   # glatte Kurve durch Stützpunkte
    P=np.array(P); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return res(PC(L,P,axis=0)(np.linspace(0,L[-1],n*4)),n)
NO,NT,NI=54,8,44    # außen, Umschlag unten, innen
# ---------- hintere Spalten (Winkel 0 = hinten Mitte ... PH = Seite), rechte Hälfte, gespiegelt
phb=np.linspace(0,PH,45); zg=np.arange(0.18,0.50,0.004); nb=len(phb)
RO=np.full((nb,len(zg)),np.nan); rA=np.zeros(nb)
for i,ph in enumerate(phb):
    for sg in (1,-1):
        seg=cut(sg*ph); P=seg.reshape(-1,2); q=P[P[:,0]>0.055]; zt=q[:,1].max(); rA[i]+=0.5*np.median(q[q[:,1]>zt-0.004,0])
        r_=np.array([rout(seg,z) for z in zg]); RO[i]=r_ if sg==1 else np.nanmean([RO[i],r_],axis=0)
rA=gaussian_filter1d(rA,3,mode='nearest'); sp=np.sin(np.radians(phb))
arc=PC([0,.05,.10,.133,.155,.172,.183,.30],[.508,.505,.4965,.486,.473,.458,.440,.30]); zA=arc(rA*sp)
U=PC([0,0.035,0.0625,0.105,0.118,0.163,0.200,0.215],[0.2630,0.2645,0.2706,0.2945,0.302,0.3345,0.367,0.380])
Rm=PC([0,20,40,60,80,100],[0.178,0.190,0.216,0.229,0.211,0.205])(phb); zM=PC([0,40,65,80,100],[0.335,0.352,0.382,0.386,0.388])(phb)
rB=np.zeros(nb); zB=np.zeros(nb)
for i,ph in enumerate(phb):
    s=sp[i]; body=RO[i]
    if ph<58:
        rb=np.nanmin(body[(zg>0.20)&(zg<0.27)]); z=0.27
        for _ in range(20):
            rl=max(rb,np.interp(z,zg,np.where(np.isnan(body),rb,body)) if ph>48 else rb); z=float(U(min(rl*s,0.215)))
        rB[i]=rl; zB[i]=z
    else:
        w=(zg>0.325)&(zg<0.402); j=np.nanargmin(np.where(w,body,np.nan)); rB[i]=body[j]; zB[i]=zg[j]
rB=gaussian_filter1d(rB,2.5,mode='nearest'); zB=gaussian_filter1d(zB,2.5,mode='nearest')
Ri=PC([0,40,65,88],[[0,.076,.429],[.050,.071,.434],[.095,.053,.449],[.119,.032,.453]],axis=0)(phb)
Ni=PC([0,40,65,88],[[0,.055,.383],[.036,.050,.383],[.064,.034,.383],[.082,.012,.382]],axis=0)(phb)
Fi=PC([0,40,65,88],[[0,.060,.22],[.055,.050,.22],[.085,.030,.22],[.10,.0,.22]],axis=0)(phb)
UP=np.array([0,0,1.]); C0=np.array([0,-.02,.205])
def inner(A,n,R,N,F,dv):
    lip=A-n*0.0125-UP*0.012; o=np.array([lip[0]-R[0],lip[1]-R[1],0]); L=np.linalg.norm(o)+1e-9; o=o/L; e=min(0.011,L*0.4)
    Vv=0.5*(lip+R); Vv[2]=min(lip[2]-0.006,R[2]-dv)
    return crv([A,A-n*0.0045+UP*0.0012,A-n*0.0100-UP*0.0035,lip,Vv,R+o*e-UP*0.005,R,R-o*e-UP*0.006,0.5*(R+N)-o*0.004,N,0.5*(N+F),F,0.4*F+0.6*C0,C0],NI)
RD=np.array([rout(cut(ph),zB[i]-0.040) for i,ph in enumerate(phb)]); RD=np.where(np.isnan(RD),rB-0.02,np.minimum(RD,rB+0.03)); RD=gaussian_filter1d(RD,2,mode='nearest')
cols=[]
for i in range(nb):
    a,za,m,zm,b,zb=rA[i],zA[i],Rm[i],zM[i],rB[i],zB[i]; zm=max(zm,zb+0.012); d=np.array([sp[i],math.cos(math.radians(phb[i])),0])
    w=ss0(30,72,phb[i]); K=np.array([[0,0],[.16,.10],[.46,.33],[.80,.66],[1,1]])*(1-w)+np.array([[0,0],[.40,.12],[.58,.34],[.72,.68],[1,1]])*w
    kt=np.r_[0,np.cumsum(np.hypot(np.diff(K[:,0])*(m-a),np.diff(K[:,1])*(za-zm)))]; q=np.linspace(0,kt[-1],60)
    up=np.c_[a+(m-a)*PC(kt,K[:,0])(q),za-(za-zm)*PC(kt,K[:,1])(q)]
    lo=bez([(m,zm),(m,zm-0.62*(zm-zb)),(b+0.50*(m-b),zb-0.007),(b-0.002,zb-0.001)],40)
    pl=np.vstack([up,lo[1:]]); pl[:,1]=np.where(pl[:,1]>0.43,np.minimum(pl[:,1],arc(np.clip(pl[:,0]*sp[i],0,.3))+0.0005),pl[:,1])
    rbd=RD[i]
    tl=np.array([[b-0.012,zb+0.004],[b-0.026,zb+0.012]]); w3=lambda q:np.c_[q[:,0]*d[0],CY+q[:,0]*d[1],q[:,1]]
    O=res(w3(pl),NO); Tl=crv(np.vstack([O[-1],w3(tl)]),NT+1)[1:]; A=O[0]
    cols.append((O,Tl,inner(A,d,Ri[i],Ni[i],Fi[i],0.022)))
# ---------- vordere Stützspalten (Katalog Vorderansicht): A Öffnungskante, B Ansatznaht, R innerer Kragen, N Nackennaht
FR=[ # A(x,y,z)              B(x,z)        R                    N                    F
 ((.165,-.018,.438),(.196,.364),(.117,.010,.448),(.086,-.012,.378),(.10,-.03,.22)),
 ((.153,-.045,.414),(.177,.354),(.101,-.013,.430),(.080,-.035,.366),(.09,-.055,.22)),
 ((.122,-.072,.390),(.141,.342),(.077,-.045,.402),(.066,-.060,.348),(.075,-.075,.22)),
 ((.086,-.090,.369),(.101,.325),(.058,-.072,.371),(.050,-.078,.330),(.055,-.090,.22)),
 ((.051,-.101,.349),(.061,.311),(.043,-.086,.348),(.036,-.088,.314),(.035,-.098,.22)),
 ((.023,-.107,.332),(.030,.305),(.022,-.094,.329),(.020,-.095,.304),(.018,-.102,.22)),
 ((.002,-.111,.319),(.006,.303),(.002,-.099,.316),(.002,-.098,.299),(.0,-.104,.22)),
 ((-.020,-.110,.306),(-.019,.302),(-.018,-.101,.303),(-.018,-.100,.294),(-.01,-.104,.22))]
def front(sd):
    out=[]
    for k,(A,B,R,N,F) in enumerate(FR):
        A,R,N,F=[np.array(q,float) for q in (A,R,N,F)]
        h=bvh.ray_cast(Vector((B[0],-1,B[1])),Vector((0,1,0))); B=np.array([B[0],h[0].y-0.0008,B[1]])
        if sd<0: lay=(0,0,0,0,0,.002,.006,.012)[k]     # linke Lage liegt unter der rechten
        else: lay=(0,0,0,0,0,-.001,-.003,.005)[k]
        for q in (A,R,N): q[1]+=lay
        n=np.array([A[0],A[1]-CY,0]); n=n/np.linalg.norm(n); H=np.clip(np.linalg.norm(A-B)/0.045,0.12,1.15)
        t=np.linspace(0,1,40); h_=PC([0,.10,.30,.60,.85,1],[0,.0045,.0110,.0135,.0095,0])(t)*H
        P=A+(B-A)*t[:,None]+n*h_[:,None]; P[:,2]-=0.004*H*np.sin(np.pi*np.clip((t-.6)/.4,0,1))
        O=res(P,NO); Tl=crv([B,B-n*0.009+UP*0.003,B-n*0.018+UP*0.008],NT+1)[1:]
        if k==0: print('  Naht y',np.round(B,3))
        out.append((O,Tl,inner(A,n,R,N,F,(.018,.012,.008,.006,.004,.003,.002,.001)[k])))
    return out
def half(sd):
    C=cols[:-1]+front(sd) if False else cols+front(sd)
    X=np.array([np.vstack([c[0],c[1],c[2]]) for c in C])
    d=np.r_[0,np.cumsum(0.5*np.linalg.norm(np.diff(X[:,0],axis=0),axis=1)+0.5*np.linalg.norm(np.diff(X[:,NO//2],axis=0),axis=1))]
    n=int(round(d[-1]/0.0056)); q=np.linspace(0,d[-1],n); Y=PC(d,X,axis=0)(q)
    Ys=gaussian_filter1d(Y,2.2,axis=0,mode='nearest'); Ys[:,NO+NT:]=gaussian_filter1d(Y[:,NO+NT:],8.0,axis=0,mode='nearest'); Ys[:,NO+NT]=Ys[:,0]; wt=(1-ss0(d[-1]-.03,d[-1]-.005,q))[:,None,None]; Y=Ys*wt+Y*(1-wt); Y[0]=X[0]
    jj=np.arange(NO); wj=(ss0(0,5,jj)*ss0(0,5,NO-1-jj))[None,:,None]; Oy=gaussian_filter1d(Y[:,:NO],3.2,axis=1,mode='nearest'); Y[:,:NO]+=(Oy-Y[:,:NO])*wj   # Knicke am Kapuzenbauch runden
    i88=d[nb-1]; back=1-ss0(i88-.02,i88+.02,q)
    return Y,back
Yr,br=half(1); Yl,bl=half(-1); Yl=Yl*np.array([-1,1,1])
P3=np.concatenate([Yl[::-1],Yr[1:]]); BK=np.concatenate([bl[::-1],br[1:]]); NC=len(P3); mid=len(Yl)-1
for k in (1,2): P3[mid-4:mid+5]=gaussian_filter1d(P3[mid-8:mid+9],1.5,axis=0,mode='nearest')[4:-4]
OUT=P3[:,:NO+NT]; INN=P3[:,NO+NT:]
def nrm3(Q):
    N=np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0)); return N/(np.linalg.norm(N,axis=2,keepdims=True)+1e-9)
N=nrm3(OUT)
if N[mid,NO//2,1]<0: N=-N
SO=np.concatenate([np.zeros((NC,1)),np.cumsum(np.linalg.norm(np.diff(OUT,axis=1),axis=2),axis=1)],1)
SI=np.concatenate([np.zeros((NC,1)),np.cumsum(np.linalg.norm(np.diff(INN,axis=1),axis=2),axis=1)],1)
al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(OUT[:,NO//3],axis=0),axis=1))]
# weiche Falten, Nahtrillen
X=OUT[...,0]; ZZ=OUT[...,2]; ss=ss0; smax=SO[:,NO-1:NO]; bk=BK[:,None]
rng=np.random.default_rng(11); n1=gaussian_filter(rng.standard_normal((NC,NO+NT)),(9,14)); n1/=n1.std()
env=ss(0.03,0.09,SO)*(1-ss(0.75,0.98,SO/smax))
def ln(x0,z0,x1,z1,w):
    d=np.array([x1-x0,z1-z0]); L=np.hypot(*d); d=d/L; qx=np.abs(X)-x0; qz=ZZ-z0; t=np.clip(qx*d[0]+qz*d[1],0,L)
    return np.exp(-(((qx-t*d[0])**2+(qz-t*d[1])**2)/w**2))
drape=(-ln(0.150,0.420,0.070,0.318,0.020)+0.55*ln(0.175,0.385,0.105,0.310,0.018)+0.45*np.exp(-(X/0.045)**2-((ZZ-0.375)/0.030)**2)-0.35*np.exp(-(X/0.05)**2-((ZZ-0.430)/0.020)**2))*env*bk
seam=np.exp(-((np.abs(X)-0.0625)/0.0035)**2)*ss(0,0.004,SO)*(ss(.09,.12,al[-1]/2-np.abs(al-al[mid])*1.0)[:,None])*bk
wid=np.clip(smax/0.045,0,1)*ss(0.030,0.040,smax)
RW=0.032; rimb=np.exp(-((SO-RW)/0.0040)**2)*wid
off=E('SH_DRAPE','0.0055')*drape+E('SH_FOLD','0.0014')*n1*env*(0.35+0.65*bk)-0.0011*seam-0.0022*rimb+0.0050*np.sqrt(np.clip(SO/0.010,0,1))*(1-ss(RW-0.012,RW-0.001,SO))*wid
off[:,NO:]=0; OUT=OUT+N*off[...,None]
Nin=nrm3(INN); n2=gaussian_filter(rng.standard_normal((NC,NI)),(7,8)); n2/=n2.std(); wi_=np.interp(np.arange(NC),np.arange(NC),wid[:,0]) if wid.ndim==2 else 1.0
sg_i=np.sign(((INN[:,3]-OUT[:,3])*Nin[:,3]).sum(1))[:,None]
INN=INN+Nin*(0.0010*n2*ss(0.02,0.05,SI)+sg_i*wi_[:,None]*0.0045*np.sqrt(np.clip(SI/0.008,0,1))*(1-ss(0.014,0.030,SI)))[...,None]
# ---------- alte Kapuze löschen: alles innerhalb/oberhalb der Ansatznaht
zS=np.concatenate([OUT[:,NO-1]]); pS=np.degrees(np.arctan2(zS[:,0],zS[:,1]-CY)); rS=np.hypot(zS[:,0],zS[:,1]-CY); o=np.argsort(pS)
def seamf(ph,q): return np.interp(ph,np.r_[pS[o]-360,pS[o],pS[o]+360],np.r_[q[o],q[o],q[o]])
import bmesh
bm=bmesh.new(); bm.from_mesh(me); kill=[]
MWl=ob.matrix_world.copy(); Mil=MWl.inverted(); inn_={}
for v in bm.verts:
    c=MWl@v.co; x,y,z=c.x,c.y-CY,c.z
    if z<0.24: inn_[v]=False; continue
    ph=math.degrees(math.atan2(x,y)); r=math.hypot(x,y); zs,rs=seamf(ph,zS[:,2]),seamf(ph,rS)
    inn_[v]=z>zs+0.009 or (r<rs-0.010 and z>zs-0.03)
    if z>zs-0.004 and r>rs-0.004:   # Rest der alten Kapuze unter die neue Kante ziehen
        k=(rs-0.004)/r; v.co=Mil@Vector((x*k,CY+y*k,z))
kill=[f_ for f_ in bm.faces if all(inn_[v] for v in f_.verts)]
print('alte Kapuze gelöscht',len(kill),'von',len(bm.faces)); bmesh.ops.delete(bm,geom=kill,context='FACES')
# Rücken/Schulter direkt unter der Kante glätten (Reste der alten Kapuze), über Position verschweißt, Schnittrand fest
grp={}
for v in bm.verts:
    if v.link_faces: grp.setdefault((round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)),[]).append(v)
Gk=list(grp.values()); gi={v:i for i,g in enumerate(Gk) for v in g}; Pw=np.array([(MWl@g[0].co)[:] for g in Gk]); nbs=[set() for _ in Gk]; ecc={}
for e_ in bm.edges:
    if e_.verts[0] in gi and e_.verts[1] in gi:
        a_,b_=gi[e_.verts[0]],gi[e_.verts[1]]
        if a_!=b_: nbs[a_].add(b_); nbs[b_].add(a_); k_=(min(a_,b_),max(a_,b_)); ecc[k_]=ecc.get(k_,0)+len(e_.link_faces)
pa=np.degrees(np.arctan2(Pw[:,0],Pw[:,1]-CY)); zz_=seamf(pa,zS[:,2]); wv=ss(-0.075,-0.035,Pw[:,2]-zz_)*(1-ss(95,120,np.abs(pa)))*(np.hypot(Pw[:,0],Pw[:,1]-CY)>0.06)
rd=set(i for k_,c_ in ecc.items() if c_<2 for i in k_); ac=np.array([i for i in np.where(wv>0.02)[0] if i not in rd]); NBk=[np.array(list(nbs[i])) for i in ac]
for _ in range(50):
    for lam in (0.5,-0.51): mn=np.array([Pw[q].mean(0) for q in NBk]); Pw[ac]+=(mn-Pw[ac])*(lam*wv[ac])[:,None]
for i in ac:
    for v in Gk[i]: v.co=Mil@Vector(Pw[i])
if me.has_custom_normals:
    bpy.context.view_layer.objects.active=ob; ob.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
bm.to_mesh(me); bm.free()
# ---------- Atlas: alte UV ×0,8 (unten links), neue Inseln oben
for d in me.uv_layers.active.data: d.uv=(d.uv[0]*0.7,d.uv[1]*0.7)
img=[i for i in bpy.data.images if i.size[0]>0][0]; w0,h0=img.size; px=np.array(img.pixels[:]).reshape(h0,w0,4)
n2_=int(round(w0/0.7)); big=np.zeros((n2_,n2_,4),np.float32); big[...,:3]=np.median(px[...,:3].reshape(-1,3),0); big[...,3]=1; big[:h0,:w0]=px
im2=bpy.data.images.new('atlas',n2_,n2_,alpha=False); im2.pixels=big.ravel().tolist(); im2.pack(); img.user_remap(im2)
RO_=(0.006,0.822,0.496,0.992); RI_=(0.504,0.822,0.994,0.992)
uu=(al-al[0])/(al[-1]-al[0]); objs=[ob]
def add(Q,Sx,R_,name,outward):
    n,m=Q.shape[:2]; u=R_[0]+uu*(R_[2]-R_[0]); vq=np.linspace(R_[3],R_[1],m)
    fc=[]; fu=[]
    for i in range(n-1):
        for j in range(m-1): fc.append((i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j)); fu.append([(u[i],vq[j]),(u[i],vq[j+1]),(u[i+1],vq[j+1]),(u[i+1],vq[j])])
    if outward: fc=[f[::-1] for f in fc]; fu=[f[::-1] for f in fu]
    vs=(np.c_[Q.reshape(-1,3),np.ones(n*m)]@Mi.T)[:,:3]
    sm=bpy.data.meshes.new(name); sm.from_pydata(vs.tolist(),[],fc); lay=sm.uv_layers.new(name=me.uv_layers.active.name); lay.data.foreach_set('uv',np.array(fu,np.float32).ravel())
    sm.materials.append(ob.active_material); so=bpy.data.objects.new(name,sm); so.matrix_world=ob.matrix_world; bpy.context.scene.collection.objects.link(so); objs.append(so); return so
j=NO//2; e1=OUT[mid,j+1]-OUT[mid,j]; e2=OUT[mid+1,j]-OUT[mid,j]; fl=np.cross(e1,e2)[1]<0
so=add(OUT,SO,RO_,'kapuze',fl); si=add(INN,SI,RI_,'kapuze_innen',not fl)
def weld(ms):
    acc={}; key=lambda c:(round(c.x,5),round(c.y,5),round(c.z,5))
    for m in ms:
        m.update()
        for f_ in m.polygons:
            f_.use_smooth=True; n=f_.normal*f_.area
            for vi in f_.vertices: k_=key(m.vertices[vi].co); acc[k_]=acc.get(k_,Vector((0,0,0)))+n
    for m in ms: m.normals_split_custom_set_from_vertices([acc[key(v.co)].normalized() if key(v.co) in acc and acc[key(v.co)].length>0 else v.normal for v in m.vertices])
weld([me]); weld([so.data,si.data])
bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in objs]; bpy.context.view_layer.objects.active=ob; bpy.ops.object.join()
fz=(zS[:,1]<0)
np.savez(D+'shell.npz',ro=np.array(RO_),ri=np.array(RI_),so=SO.astype(np.float32),si=SI.astype(np.float32),smax=smax[:,0],bk=BK,xo=OUT[...,0].astype(np.float32),zo=OUT[...,2].astype(np.float32),OUT=OUT,
  xi=INN[...,0].astype(np.float32),yi=INN[...,1].astype(np.float32),zi=INN[...,2].astype(np.float32),ux=U.x,uz=U(U.x),fx=zS[fz,0],fz=zS[fz,2],NO=NO,mid=mid)
for zt_,xt in ((.462,.181),(.440,.184),(.419,.187),(.397,.192),(.381,.207),(.367,.200)):
    k=np.abs(OUT[...,2]-zt_)<0.004; print('Silhouette z %.3f Katalog %.3f Modell %.3f'%(zt_,xt,np.abs(OUT[...,0][k]).max()))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
print('Kapuze neu: Spalten',NC,'z max %.3f'%OUT[...,2].max())
