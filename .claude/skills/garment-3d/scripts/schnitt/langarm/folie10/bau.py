import bpy,bmesh,math,sys,os,numpy as np
D=os.getcwd()+'/'; sys.path.insert(0,D); import netz as N
bpy.ops.wm.read_factory_settings(use_empty=True)
def gitter(Q,uv,flip,wrap=False,weg=None):
    n,m=Q.shape[:2]; fc=[];fu=[]
    for i in range(n if wrap else n-1):
        i2=(i+1)%n
        for j in range(m-1):
            if weg is not None and weg[i,j]: continue
            f=[(i,j),(i,j+1),(i2,j+1),(i2,j)]; g=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            if flip: f=f[::-1]; g=g[::-1]
            fc.append([a*m+b for a,b in f]); fu.append([uv[a,b] for a,b in g])
    return Q.reshape(-1,3),fc,fu
def obj(name,parts,mat,weld=1e-6):
    V=[];Fc=[];U=[]; o=0
    for Q,fc,fu in parts: V.append(Q); Fc+=[[a+o for a in f] for f in fc]; U+=fu; o+=len(Q)
    me=bpy.data.meshes.new(name); me.from_pydata(np.vstack(V).tolist(),[],Fc); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([q for f in U for q in f],np.float32).ravel())
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=weld); bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-7); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    me.materials.append(mat); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); return ob
def richt(Q,sg):   # Umlaufsinn so, dass die Normale nach außen zeigt
    i,j=Q.shape[0]//2,Q.shape[1]//2; e1=Q[i,j+1]-Q[i,j]; e2=Q[i+1,j]-Q[i,j]; return np.cross(e1,e2)[1]*sg<0
def stoff(name,tex=None,nrmtex=None,col=(0.05,0.05,0.055)):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0.02
    if tex: t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(D+tex); nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(*col,1)
    if nrmtex: t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(D+nrmtex); t.image.colorspace_settings.name='Non-Color'; q=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'],q.inputs['Color']); nt.links.new(q.outputs['Normal'],b.inputs['Normal'])
    return m
GREY=os.environ.get('GREY')=='1'
mA=stoff('Stoff',None if GREY else 'tex.png',None if GREY else 'normal.png',(0.45,0.45,0.45) if GREY else (0.05,)*3)
mI=stoff('Innen',None if GREY else 'innen.png',None,(0.25,0.22,0.2))
# V-Schlitz am offenen Reißverschluss: Zellen zwischen den Zahnbahnen weglassen, die Schnittkante liegt unter dem Band
def im_vieleck(V,p):
    x,y=p[:,0],p[:,1]; r=np.zeros(len(p),bool)
    for (x0,y0),(x1,y1) in zip(V,np.roll(V,-1,0)): r^=((y0>y)!=(y1>y))&(x<(x1-x0)*(y-y0)/((y1-y0) if y1!=y0 else 1e-9)+x0)
    return r
_F,_B={},{}; exec(open('masse.py').read(),{'np':np,'F':_F,'B':_B})
_zl,_zr=_F['zipL'],_F['zipR']; _k=lambda P,d: np.vstack([[P[5,0]+d-4*np.sign(d),120],np.c_[P[5:,0]+d,P[5:,1]]]); VSCH=np.vstack([_k(_zl,-2.6),_k(_zr,2.6)[::-1]]); VSCH[len(VSCH)//2-1:len(VSCH)//2+1,1]+=3
def schlitz(Ph): c=.25*(Ph[:-1,:-1]+Ph[1:,:-1]+Ph[:-1,1:]+Ph[1:,1:]); return im_vieleck(VSCH,c.reshape(-1,2)).reshape(c.shape[:2])
aus=[gitter(N.X[t],N.UVN[t],richt(N.X[t],N.SG[t]),weg=schlitz(N.F['rumpf_v_Ph']) if t=='rumpf_v' else None) for t in N.T]
kq=N.KR; e1=kq[5,6]-kq[5,5]; e2=kq[6,5]-kq[5,5]; c=kq[:,5].mean(0); fl=np.dot(np.cross(e1,e2)[:2],(kq[5,5]-c)[:2])<0
aus.append(gitter(kq,N.KUV,fl,False))
o1=obj('stoff',aus,mA)
# Innenseite: 4 mm nach innen versetzt; an den Säumen durch schmale Kantenstreifen verbunden
from scipy.ndimage import gaussian_filter as gf
def _nrm(t):
    n=N.norm(N.X[t],N.SG[t]); n=np.stack([gf(n[...,k],3,mode='nearest') for k in range(3)],-1); return n/(np.linalg.norm(n,axis=2,keepdims=True)+1e-9)
NN={t:_nrm(t) for t in N.T}; _u=lambda a: a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-9)
def _rand(t,ziel,spalte=None,zeile=None,rows=None):   # Normale am Rand setzen und weich in die Fläche auslaufen lassen
    n=NN[t]
    if zeile is not None: d=ziel-n[zeile]; n+=d[None]*np.exp(-(np.arange(len(n))/4.)**2)[:,None,None]
    else:
        k=np.arange(n.shape[1]); k=k if spalte==0 else k[::-1]; r=np.arange(len(n)) if rows is None else rows; n[r]+=(ziel-n[r,spalte])[:,None]*np.exp(-(k/4.)**2)[None,:,None]
    NN[t]=_u(n)
# An den Nähten haben beide Teile dieselbe Normale: Innenlage trifft sich dort ohne Zacke
_ar=np.arange(N.NS-1,len(N.X['rumpf_v']))
for _ in range(2):
    for a_,b_ in (('rumpf_v','rumpf_h'),('arm_vL','arm_hL'),('arm_vR','arm_hR')):
        for c_ in (0,-1):
            r_=np.arange(N.NS) if a_=='rumpf_v' else np.arange(len(N.X[a_])); z_=_u(NN[a_][r_,c_]+NN[b_][r_,c_]); _rand(a_,z_,c_,rows=r_); _rand(b_,z_,c_,rows=r_)
    for sd,c_ in (('L',0),('R',-1)):
        for w_ in 'vh':
            a_,b_='rumpf_'+w_,'arm_'+w_+sd; assert np.abs(N.X[a_][_ar[::-1],c_]-N.X[b_][0]).max()<2e-3,np.abs(N.X[a_][_ar[::-1],c_]-N.X[b_][0]).max(); z_=_u(NN[a_][_ar[::-1],c_]+NN[b_][0]); _rand(b_,z_,zeile=0); _rand(a_,z_[::-1],c_,rows=_ar)
TH=0.0042; inn=[]; inA=[]; kan=[]; INN={}
for t in N.T:
    Q=N.X[t]; n=NN[t]
    D_=np.abs(Q[...,1]); lim=N.F[t+'_D']; w=np.clip(lim/0.012,0,1)[...,None]
    cx=np.zeros_like(Q); cx[...,0]=np.sign(N.F[t+'_P'][...,0:1].mean()-Q[...,0]*0-0)*0
    I=Q-n*TH
    from scipy.ndimage import minimum_filter as _mf
    _t=_mf(N.SG[t]*Q[...,1],size=(9,7),mode='nearest')-0.0022; _k=np.clip((lim-0.030)/0.015,0,1)*(1 if t.startswith('arm') else (np.arange(len(Q))<len(Q)-50)[:,None]); _y=N.SG[t]*I[...,1]; I[...,1]=N.SG[t]*(_y+(np.minimum(_y,_t)-_y)*_k)   # Futter liegt auch in tiefen Falten innen
    if t.startswith('rumpf'):   # Innenlage bleibt innerhalb des Kragens
        from scipy.spatial import cKDTree
        dd,ii=cKDTree(N.F['seam']).query(I); q=I-N.F['seam'][ii]; b_=(q*N.F['knor'][ii]).sum(-1); a_=(q*N.F['kdir'][ii]).sum(-1); I=I-N.F['knor'][ii]*(np.maximum(b_-(-0.0046+np.maximum(-a_-0.003,0)*0.55),0)*np.clip((0.045-dd)/0.02,0,1))[...,None]
    uvI=np.stack([Q[...,0]*1.6,Q[...,2]*1.6],-1); f=richt(Q,N.SG[t]); si=np.unique(np.r_[0:3,(np.arange(N.NS-6,N.NS+14) if t.startswith("rumpf") else 0),np.arange(0,I.shape[0],3),I.shape[0]-1]); sj=np.unique(np.r_[0:4,np.arange(4,I.shape[1]-4,3),I.shape[1]-4:I.shape[1]]); 
    if t.startswith('arm'):   # Ärmel innen: eigene Karte, v = 1 am Saum, 0 am Armloch (wird zum Rumpf hin dunkel)
        l_=np.r_[np.zeros((1,Q.shape[1])),np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=2),0)]; b_=np.concatenate([np.zeros((len(Q),1)),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2),1)],1); uvI=np.stack([b_*2.2,0.01+0.98*l_/l_[-1:]],-1)
    if t=='rumpf_v': si=np.unique(np.r_[si,np.where(N.F['rumpf_v_Ph'][:,95,1]<250)[0]]); sj=np.unique(np.r_[sj,np.arange(80,112)])
    g_=gitter(I[si][:,sj],uvI[si][:,sj],not f,weg=schlitz(N.F['rumpf_v_Ph'][si][:,sj]) if t=='rumpf_v' else None)
    if 0:   # an der Achselkante liegt die Innenlage dichter als die Außenlage gekrümmt ist: dort weglassen (Außenstoff ist beidseitig)
        dz=lim[si][:,sj].ravel(); jj=np.broadcast_to(sj,(len(si),len(sj))).ravel(); be=[k for k,fc in enumerate(g_[1]) if not (dz[fc].min()<0.036 and jj[fc].min()>I.shape[1]*0.55 and fc[0]//len(sj)<len(si)*0.45)]; g_=(g_[0],[g_[1][k] for k in be],[g_[2][k] for k in be])
    (inA if t.startswith('arm') else inn).append(g_)
    INN[t]=I
    r=(0 if t.startswith('rumpf') else -1); E=Q[r]; Ei=I[r]; Eo=0.5*(E+Ei)+np.array([0,0,-0.0012]); S_=np.stack([E,Eo,Ei],0) if r==-1 else np.stack([Ei,Eo,E],0); rr=(0,2,4) if r==0 else (-1,-3,-5); us=[N.UVN[t][k] for k in rr]; kan.append(gitter(S_,np.stack(us if r==-1 else us[::-1],0),f))
# Dunkler Abschluss im Armloch: durch den Ärmel scheint kein heller Hintergrund, man sieht nur Tiefe
mT=stoff('Tiefe',None,None,(0.10,0.09,0.08) if GREY else (0.003,0.004,0.008)); tief=[]
for sd in 'LR':
    lo=np.vstack([INN['arm_v'+sd][3],INN['arm_h'+sd][3][-2:0:-1]]); ce=lo.mean(0); S_=np.linspace(1,0.02,9); Rg=np.stack([ce+(lo-ce)*q_+np.array([-np.sign(ce[0])*0.030*(1-q_**2),0,0]) for q_ in S_],1); tief.append(gitter(Rg,np.zeros((len(lo)+1,9,2)),sd=='L',True))
obj('tiefe',tief,mT)
# Nackenband innen: schmaler Streifen unter der hinteren Kragennaht wie im Ausschnitt des Fotos
mB=stoff('Nackenband',None,None,(0.33,0.30,0.27) if GREY else (0.020,0.025,0.050)); nf_=int(N.F['nf']); se_=N.F['seam'][nf_-1:]; kd_=N.F['kdir'][nf_-1:]; no_=N.F['knor'][nf_-1:]; mi_=se_.mean(0)*np.array([1,0,1]); Xi=INN['rumpf_h'].reshape(-1,3); from scipy.spatial import cKDTree as _T; tb_=_T(Xi)
bd=[]
for a_,hb in ((0.0075,0.0),(0.0078,0.0012),(0.0120,0.0016),(0.0162,0.0012),(0.0165,0.0)):
    P_=se_-kd_*a_; d_,i_=tb_.query(P_,k=6); w_=1/(d_+2e-3); P_=(Xi[i_]*w_[...,None]).sum(1)/w_.sum(1)[:,None]; e_=np.arange(len(P_)); e_=np.clip((np.minimum(e_,e_[::-1])-8)/22,0,1); P_=P_-no_*(0.0004+(0.0012+hb)*e_)[:,None]; P_=np.stack([gf(P_[:,q],2,mode='nearest') for q in range(3)],1); bd.append(P_)
obj('nackenband',[gitter(np.stack(bd,1)[4:-4],np.zeros((len(se_)-8,5,2)),False)],mB)
o2=obj('innen',inn,mI); obj('innen_arm',inA,stoff('InnenArm',None if GREY else 'innen_arm.png',None,(0.25,0.22,0.2))); o3=obj('kante',kan,mA)
if not GREY and os.path.exists(D+'druck.npz'):
    Z=np.load(D+'druck.npz')
    for k in [q for q in ('v','h','vL','vR') if 'uv_'+q in Z]:
        t='rumpf_'+k if len(k)==1 else 'arm_'+k; Q=N.X[t]; n=N.norm(Q,N.SG[t]); uv=Z['uv_'+k]; i0,i1,j0,j1=Z['box_'+k]
        md=bpy.data.materials.new('druck_'+k); md.use_nodes=True; nt=md.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=bpy.data.images.load(D+'decal_%s.png'%('arm' if len(k)>1 else 'front' if k=='v' else 'back')); ti.extension='CLIP'
        nt.links.new(ti.outputs['Color'],b.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'],b.inputs['Alpha']); b.inputs['Roughness'].default_value=0.85; b.inputs['Specular IOR Level'].default_value=0.05
        try: md.surface_render_method='BLENDED'
        except Exception: pass
        obj('druck_'+k,[gitter((Q+n*0.0005)[i0:i1,j0:j1],uv[i0:i1,j0:j1],richt(Q,N.SG[t]))],md)
if not GREY and os.path.exists(D+'nacken.png'):   # Nackenband und Druck innen
    Q=N.X['rumpf_h']; n=N.norm(Q,1); i0,i1=int(N.F['i0']),int(N.F['i1']); a=np.r_[np.cumsum(np.linalg.norm(np.diff(Q[::-1],axis=0),axis=2),0)[::-1],np.zeros((1,Q.shape[1]))]; r0=int(np.argmin(np.abs(a[:,(i0+i1)//2]-0.055))); I=Q-n*0.0050; bx=0.125; xc=0.5*(Q[-1,i0,0]+Q[-1,i1,0])
    md=bpy.data.materials.new('druck_n'); md.use_nodes=True; nt=md.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=bpy.data.images.load(D+'nacken.png'); ti.extension='EXTEND'; nt.links.new(ti.outputs['Color'],b.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'],b.inputs['Alpha']); b.inputs['Roughness'].default_value=0.9; b.inputs['Specular IOR Level'].default_value=0.03
    try: md.surface_render_method='BLENDED'
    except Exception: pass
    uvn=np.stack([(Q[...,0]-xc)/(2*bx)+0.5,1-a/0.05],-1); obj('druck_n',[gitter(I[r0:,i0+3:i1-2],uvn[r0:,i0+3:i1-2],not richt(Q,1))],md)
# ---- Reißverschluss: Band, Zähne, Schieber
def glanz(name,col,rau,met):
    m=bpy.data.materials.new(name); m.use_nodes=True; q=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); q.inputs['Base Color'].default_value=(*col,1); q.inputs['Roughness'].default_value=rau; q.inputs['Metallic'].default_value=met; return m
mBd=stoff('Band',None,None,(0.05,0.05,0.05) if GREY else (0.0045,0.0050,0.0095)); mZ=glanz('Metall',(0.62,0.63,0.65),0.42,0.9); mK=glanz('MetallKoerper',(0.15,0.153,0.165),0.55,0.88); mS=glanz('MetallSchieber',(0.31,0.315,0.33),0.62,0.9); mZd=glanz('MetallDunkel',(0.085,0.09,0.105),0.55,0.6)
einh=lambda v: v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def rahmen(P,Nn,aus):   # Längsrichtung, Normale, Querrichtung (zeigt nach aus)
    T=einh(np.gradient(P,axis=0)); Q=einh(np.cross(Nn,T)); Q*=np.sign((Q*np.array(aus)).sum(1).mean()); return T,einh(np.cross(T,Q)*np.sign((np.cross(T,Q)*Nn).sum(1).mean())),Q
def drehen(S,Nn): e1=S[5,1]-S[5,0]; e2=S[6,0]-S[5,0]; return np.dot(np.cross(e1,e2),Nn[5])<0
def zaehne(P,T,Nn,Q,q0,q1,h0,h1,teil,la,vers=0.):   # Zahn = Quader mit gebrochenen Kanten
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; V=[];F_=[];U=[]
    for s_ in np.arange(teil*(.5+vers),L[-1]-la*.5,teil):
        g=lambda A: np.array([np.interp(s_,L,A[:,k]) for k in range(3)]); p,t,n,q=g(P),einh(g(T)),einh(g(Nn)),einh(g(Q)); qm=.5*(q0+q1); o=len(V)
        for h,k in ((h0,1.),(h0+(h1-h0)*.6,1.),(h1,.62)):
            for a_,b_ in ((-1,-1),(1,-1),(1,1),(-1,1)): V.append(p+t*a_*la*.5*k+q*(qm+b_*.5*(q1-q0)*(k if k==1 else .78))+n*h)
        fs=[(8,9,10,11)]+[(4*r+i,4*r+(i+1)%4,4*(r+1)+(i+1)%4,4*(r+1)+i) for r in range(2) for i in range(4)]; w=np.dot(np.cross(t,q),n)>0
        for f in fs: F_.append([o+i for i in (f if w else f[::-1])]); U.append([(0,0)]*4)
    return np.array(V),F_,U
def flach(parts,mat,name):
    o_=obj(name,parts,mat,1e-7)
    for p in o_.data.polygons: p.use_smooth=False
ba=[]; ka=[]; ze=[]
for P,Nn,x_,c_ in ((N.F['zl'],N.F['nzl'],-1,0),(N.F['zr'],N.F['nzr'],1,-1)):
    T,Nn,Q=rahmen(P,Nn,(x_,0,0)); S_=np.stack([P+Q*q+Nn*h for q,h in ((-.0004,-.0085),(-.0010,-.0010),(-.0004,.0006),(.0022,.0013),(.0056,.0014),(.0066,.0010),(.0072,-.0012))],1); ba.append(gitter(S_,np.zeros(S_.shape[:2]+(2,)),drehen(S_[:,3:],Nn))); ze.append(zaehne(P,T,Nn,Q,-.0024,.0022,.0004,.0028,.0036,.0023))
    K_=N.KR[c_]; a_=N.F['prof'][:,0]; ob=int(N.F['oben']); t_=np.linspace(0,.995,14); g=lambda i0,i1,rev: np.stack([np.interp(t_,a_[i0:i1][::-1] if rev else a_[i0:i1],(K_[i0:i1,k][::-1] if rev else K_[i0:i1,k])) for k in range(3)],1); A_=g(0,ob+1,False); B_=g(ob,len(a_),True); C_=np.stack([A_,.5*(A_+B_)+Q[0]*-.0012,B_],1); fl_=np.dot(np.cross(C_[5,1]-C_[5,0],C_[6,0]-C_[5,0]),-Q[0])<0; ka.append(gitter(C_,np.zeros((14,3,2)),fl_))
P,Nn=N.F['zm'],N.F['nzm']; T,Nn,Q=rahmen(P,Nn,(1,0,0)); j_=N.F['zmy']<=363; S_=np.stack([P+Q*q+Nn*h for q,h in ((-.0100,-.0010),(-.0092,.0004),(-.0040,.0006),(0,.0008),(.0040,.0006),(.0092,.0004),(.0100,-.0010))],1)[j_]; ba.append(gitter(S_,np.zeros(S_.shape[:2]+(2,)),drehen(S_[:,2:],Nn))); 
flach([zaehne(P[j_],T[j_],Nn[j_],Q[j_],-.0021,.0006,.0004,.0018,.0030,.0024),zaehne(P[j_],T[j_],Nn[j_],Q[j_],-.0006,.0021,.0004,.0018,.0030,.0024,.5)],mZd,'zaehne_zu'); flach(ze,mZ,'zaehne_offen'); obj('band',ba,mBd); obj('kragenkante',ka,mBd)
def platte(aussen,loecher,z0,dick,fase,name,mat=None):   # flaches Metallteil in Fotolage (Pixel), auf die Stofffläche gelegt
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=dick/2-fase; cu.bevel_depth=fase; cu.bevel_resolution=2; cu.offset=-fase
    for L_ in [aussen]+loecher:
        sp_=cu.splines.new('POLY'); sp_.points.add(len(L_)-1); sp_.use_cyclic_u=True
        for p_,(x,y) in zip(sp_.points,L_): p_.co=((x-543.4)/870,-y/870,0,1)
    ob_=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(ob_); me=bpy.data.meshes.new_from_object(ob_.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob_)
    y_=N.F['zmy']; i=int(np.abs(y_-242).argmin()); O_=P[i]; t=einh(P[i+25]-P[i-15]); n=einh(Nn[i]-t*np.dot(Nn[i],t)); q=np.cross(n,t); q*=np.sign(q[0])
    for v in me.vertices: x,y,z=v.co; w=O_+q*x-t*(y+242/870)+n*(z+z0); v.co=w
    if np.dot(np.cross(q,-t),n)<0: me.flip_normals()
    for p_ in me.polygons: p_.use_smooth=False
    me.materials.append(mat or mS); ob_=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob_)
def rund(E_,r=1.6,n=5):   # Ecken runden
    E_=np.array(E_,float); o=[]
    for i in range(len(E_)):
        a,b,c=E_[i-1],E_[i],E_[(i+1)%len(E_)]; u,v=einh(a-b),einh(c-b); k=min(r,.45*np.linalg.norm(a-b),.45*np.linalg.norm(c-b)); p0,p2=b+u*k,b+v*k
        for t in np.linspace(0,1,n): o.append((1-t)**2*p0+2*t*(1-t)*b+t*t*p2)
    return o
kreis=lambda x,y,r: [(x+r*np.cos(a),y+r*np.sin(a)) for a in np.linspace(0,2*np.pi,20,endpoint=False)]
platte(rund([(534.4,221),(538.5,219.5),(543.4,224.5),(548.3,219.5),(552.4,221),(552.6,231),(550.4,243),(536.4,243),(534.2,231)],2.2),[],.0040,.0044,.0010,'schieber',mK)
platte(rund([(540.2,226.5),(546.6,226.5),(547.0,235.0),(539.8,235.0)],1.6),[],.0075,.0030,.0008,'buegel',mK); platte(kreis(543.4,240.2,3.6),[],.0068,.0010,.0003,'loch',mBd); platte(rund([(539.6,251.4),(547.2,251.4),(549.4,262.4),(537.4,262.4)],1.4),[],.0066,.0010,.0003,'loch2',mBd)
platte(rund([(537.4,233),(549.4,233),(550.0,246),(552.6,263.8),(551.0,266),(535.8,266),(534.2,263.8),(536.8,246)],2.2),[kreis(543.4,240.2,3.3),rund([(540.0,251.8),(546.8,251.8),(549.0,262.0),(537.8,262.0)],1.4)],.0082,.0022,.0006,'zipper')
# Beleg hinter der linken Zahnreihe, im offenen Schlitz sichtbar
P,Nn=N.F['zl'],N.F['nzl']; T,Nn,Q=rahmen(P,Nn,(1,0,0)); t_=np.linspace(0,1,len(P)); _g=lambda x: (lambda q:q*q*(3-2*q))(np.clip(x,0,1)); b_=.0125*_g((t_-.04)/.42)*_g((1-t_)/.45); S_=np.stack([P-Q*.004-Nn*.0075+Q*(b_[:,None]*q+.0035*q)-Nn*(.0035*q*q) for q in (0,.5,.92,1.)],1)[14:-4]; obj('beleg',[gitter(S_,np.stack([S_[...,0]*1.6,S_[...,2]*1.6],-1),drehen(S_,Nn[14:]))],stoff('Beleg',None,None,(.25,.22,.2) if GREY else (.0050,.0075,.018)))
print('Dreiecke',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
bpy.ops.export_scene.gltf(filepath=D+'tee.glb',export_format='GLB',export_image_format='AUTO')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP','64')); sc.cycles.use_denoising=True; sc.view_settings.view_transform='Standard'; EX=float(os.environ.get('EXPO','0.0')); sc.view_settings.exposure=EX
sc.render.resolution_x=840; sc.render.resolution_y=980; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; wn=w.node_tree.nodes; wl=w.node_tree.links; bg=wn['Background']; bg.inputs[0].default_value=(0.9,0.9,0.92,1); bg.inputs[1].default_value=1.0
bg2=wn.new('ShaderNodeBackground'); bg2.inputs[0].default_value=(1,1,1,1); bg2.inputs[1].default_value=2**(-EX); lp=wn.new('ShaderNodeLightPath'); mx=wn.new('ShaderNodeMixShader'); wl.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); wl.new(bg.outputs[0],mx.inputs[1]); wl.new(bg2.outputs[0],mx.inputs[2]); wl.new(mx.outputs[0],wn['World Output'].inputs[0])
piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv)
for n_,(rot,e) in {'key':((50,0,-35),3.0),'fill':((60,0,145),2.2),'top':((35,0,-10),3.4)}.items():
    L=bpy.data.lights.new(n_,'SUN'); L.energy=e; L.angle=math.radians(20); o=bpy.data.objects.new(n_,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]; o.parent=piv
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=float(os.environ.get('ORT','1.25')); cam.parent=piv; cam.location=(0,-3,3*math.tan(math.radians(8))); cam.rotation_euler=(math.radians(82),0,0)
bpy.ops.wm.save_as_mainfile(filepath=D+'scene.blend')
