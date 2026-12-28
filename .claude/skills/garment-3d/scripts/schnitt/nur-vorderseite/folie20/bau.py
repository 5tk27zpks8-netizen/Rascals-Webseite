import bpy,bmesh,math,sys,os,numpy as np
D=os.getcwd()+'/'; sys.path.insert(0,D); import netz as N
bpy.ops.wm.read_factory_settings(use_empty=True)
def gitter(Q,uv,flip,wrap=False):
    n,m=Q.shape[:2]; fc=[];fu=[]
    for i in range(n if wrap else n-1):
        i2=(i+1)%n
        for j in range(m-1):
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
aus=[gitter(N.X[t],N.UVN[t],richt(N.X[t],N.SG[t])) for t in N.T]
kq=N.KR; e1=kq[5,6]-kq[5,5]; e2=kq[6,5]-kq[5,5]; c=kq[:,5].mean(0); fl=np.dot(np.cross(e1,e2)[:2],(kq[5,5]-c)[:2])<0
PO=np.load(D+'polo.npz'); leiste=gitter(PO['LE'],PO['LU'],richt(PO['LE'],-1)); aus.append(leiste)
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
    if t.startswith('rumpf'):   # Innenlage bleibt innerhalb des Kragens
        from scipy.spatial import cKDTree
        dd,ii=cKDTree(N.F['seam']).query(I); q=I-N.F['seam'][ii]; b_=(q*N.F['knor'][ii]).sum(-1); a_=(q*N.F['kdir'][ii]).sum(-1); I=I-N.F['knor'][ii]*(np.maximum(b_-(-0.0046+np.maximum(-a_-0.003,0)*0.55),0)*np.clip((0.045-dd)/0.02,0,1))[...,None]
    uvI=np.stack([Q[...,0]*1.6,Q[...,2]*1.6],-1); f=richt(Q,N.SG[t]); si=np.unique(np.r_[0:3,(np.arange(N.NS-6,N.NS+14) if t.startswith("rumpf") else 0),np.arange(0,I.shape[0],3),I.shape[0]-1]); sj=np.unique(np.r_[0:4,np.arange(4,I.shape[1]-4,3),I.shape[1]-4:I.shape[1]]); 
    if t=='rumpf_v': _sp=int(N.F['i0'])+int(Q[-1,int(N.F['i0']):int(N.F['i1'])+1,2].argmin()); sj=np.unique(np.r_[sj,np.arange(_sp-8,_sp+9)])   # V-Spitze innen nicht auslassen
    if t.startswith('arm'):   # Ärmel innen: eigene Karte, v = 1 am Saum, 0 am Armloch (wird zum Rumpf hin dunkel)
        l_=np.r_[np.zeros((1,Q.shape[1])),np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=2),0)]; b_=np.concatenate([np.zeros((len(Q),1)),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2),1)],1); uvI=np.stack([b_*2.2,0.01+0.98*l_/l_[-1:]],-1)
    g_=gitter(I[si][:,sj],uvI[si][:,sj],not f)
    if 0:   # an der Achselkante liegt die Innenlage dichter als die Außenlage gekrümmt ist: dort weglassen (Außenstoff ist beidseitig)
        dz=lim[si][:,sj].ravel(); jj=np.broadcast_to(sj,(len(si),len(sj))).ravel(); be=[k for k,fc in enumerate(g_[1]) if not (dz[fc].min()<0.036 and jj[fc].min()>I.shape[1]*0.55 and fc[0]//len(sj)<len(si)*0.45)]; g_=(g_[0],[g_[1][k] for k in be],[g_[2][k] for k in be])
    (inA if t.startswith('arm') else inn).append(g_)
    INN[t]=I
    r=(0 if t.startswith('rumpf') else -1); E=Q[r]; Ei=I[r]; Eo=0.5*(E+Ei)+np.array([0,0,-0.0012]); S_=np.stack([E,Eo,Ei],0) if r==-1 else np.stack([Ei,Eo,E],0); rr=(0,2,4) if r==0 else (-1,-3,-5); us=[N.UVN[t][k] for k in (rr if r==0 else (-1,-2,-1))]; kan.append(gitter(S_,np.stack(us if r==-1 else us[::-1],0),f))
# Dunkler Abschluss im Armloch: durch den Ärmel scheint kein heller Hintergrund, man sieht nur Tiefe
mT=stoff('Tiefe',None,None,(0.10,0.09,0.08) if GREY else (0.0010,0.0012,0.0026)); tief=[]
for sd in 'LR':
    lo=np.vstack([INN['arm_v'+sd][3],INN['arm_h'+sd][3][-2:0:-1]]); ce=lo.mean(0); S_=np.linspace(1,0.02,9); Rg=np.stack([ce+(lo-ce)*q_+np.array([-np.sign(ce[0])*0.030*(1-q_**2),0,0]) for q_ in S_],1); tief.append(gitter(Rg,np.zeros((len(lo)+1,9,2)),sd=='L',True))
obj('tiefe',tief,mT)
def flip(Q,nr): i,j=Q.shape[0]//2,min(Q.shape[1]//2,Q.shape[1]-2); return np.dot(np.cross(Q[i,j+1]-Q[i,j],Q[i+1,j]-Q[i,j]),nr)<0
# Nackenband innen: schmaler Streifen unter der hinteren Kragennaht wie im Ausschnitt des Fotos
mB=stoff('Nackenband',None,None,(0.90,0.90,0.92)); mB2=stoff('NackenbandRot',None,None,(0.98,0.009,0.036)); nf_=int(N.F['nf']); se_=N.F['seam'][nf_-1:]; kd_=N.F['kdir'][nf_-1:]; no_=N.F['knor'][nf_-1:]; mi_=se_.mean(0)*np.array([1,0,1]); Xi=INN['rumpf_h'].reshape(-1,3); from scipy.spatial import cKDTree as _T; tb_=_T(Xi)
_ST=PO['ST'][int(PO['aL'])-21:int(PO['aR'])+30]; _bw=np.arange(len(_ST)); _bw=np.clip(np.minimum(_bw,_bw[::-1])/7.,0,1)[:,None]; _up=_u(_ST[:,4]-_ST[:,0]); _ni=_u(np.cross(np.gradient(_ST[:,0],axis=0),_up)); _ni*=np.sign(((_ST[:,0].mean(0)-_ST[:,0])*_ni).sum(-1).mean())   # Band hängt als Verlängerung unter dem Steg
_b=np.stack([_ST[:,0]-_up*a_*_bw+_ni*(o_*(.35+.65*_bw)) for a_,o_ in ((-0.0010,0.0002),(0.0,0.0011),(0.0046,0.0014),(0.0092,0.0010),(0.0098,-0.0012))],1)
if os.environ.get('PO_BAND'): obj('nackenband',[gitter(_b[:,:3],np.zeros((len(_b),3,2)),flip(_b[:,:3],_ni[len(_ni)//2]))],mB); obj('nackenband_rot',[gitter(_b[:,2:],np.zeros((len(_b),3,2)),flip(_b[:,2:],_ni[len(_ni)//2]))],mB2)   # weißer und roter Streifen wie im Foto
# Kante des offenen Ausschnitts (V) schließen
_X,_I=N.X['rumpf_v'],INN['rumpf_v']; _i=np.arange(int(N.F['i0']),int(N.F['i1'])+1); _S=np.stack([_X[-1,_i],0.5*(_X[-1,_i]+_I[-1,_i]),_I[-1,_i]],0); _u=np.stack([N.UVN['rumpf_v'][k,_i] for k in (-5,-7,-9)],0); kan.append(gitter(_S,_u,False)); kan.append(gitter(_S,_u,True))   # Kante von beiden Seiten sichtbar
mK=stoff('Kragen',None if GREY else 'kragen.png',None,(0.45,0.45,0.45)); mKn=stoff('Knopf',None,None,(0.3,0.3,0.3) if GREY else tuple(float(c) for c in os.environ.get('PO_KNF','0.024,0.025,0.024').split(','))); mKn.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.18; mKn.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.38; mLo=stoff('Loch',None,None,(0.0015,0.0017,0.0025))
_m=(int(PO['aL'])+int(PO['aR']))//2; _n=np.array([0,1.,0]); Lq,Uq,Sq,Oq=PO['L'],PO['U'],PO['ST'],PO['SO']; uL,uU,uS,uO=[PO['uv_'+k] for k in ('L','U','ST','SO')]
_cu=lambda uvk,Q: np.repeat(uvk[:,None],Q.shape[1],1)
teile=[gitter(Lq,uL,flip(Lq,_n)),gitter(Uq,uU,flip(Uq,-_n)),gitter(Sq[:,:12],uS[:,:12],flip(Sq[:,:8],-_n)),gitter(Sq[:,11:],uS[:,11:],flip(Sq[:,:8],-_n)),gitter(Oq,uO,flip(Oq,_n)),gitter(PO['R1'],_cu(uL[:,-1],PO['R1']),flip(PO['R1'],np.array([0,0,-1.]))),gitter(PO['R2'],_cu(uL[0],PO['R2']),flip(PO['R2'],Lq[0,12]-Lq[2,12])),gitter(PO['R3'],_cu(uL[-1],PO['R3']),flip(PO['R3'],Lq[-1,12]-Lq[-3,12])),gitter(PO['K1'],_cu(uS[0,:10],PO['K1']),flip(PO['K1'],Lq[0,12]-Lq[2,12])),gitter(PO['K2'],_cu(uS[-1,:10],PO['K2']),flip(PO['K2'],Lq[-1,12]-Lq[-3,12]))]
obj('kragen',teile,mK)
kp_=[gitter(k,np.zeros((33,k.shape[1],2)),flip(k,a[0]),True) for k,a in zip(PO['kn'],PO['kna'])]; obj('knopf',kp_[:1],mKn); mK2=mKn.copy(); mK2.name='Knopf2'; mK2.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.0035,.0035,.008,1) if not GREY else (.3,.3,.3,1); obj('knopf2',kp_[1:],mK2)
_w=np.linspace(0,2*np.pi,13)[:-1]; lo_=[]
for P4,a,R_ in zip(PO['loch'],PO['kna'],PO['kr']):
    for p in P4: Q=p[None,None]+(np.cos(_w)[:,None,None]*a[1]+np.sin(_w)[:,None,None]*a[2])*np.array([0,.125*R_])[None,:,None]; lo_.append(gitter(Q,np.zeros((13,2,2)),flip(Q,a[0]),True))
obj('loch',lo_,mLo)
o2=obj('innen',inn,mI); obj('innen_arm',inA,stoff('InnenArm',None if GREY else 'innen_arm.png',None,(0.25,0.22,0.2))); o3=obj('kante',kan,mA)
if not GREY and os.path.exists(D+'druck.npz'):
    Z=np.load(D+'druck.npz')
    for k in [q for q in ('v','h','vL','vR') if 'uv_'+q in Z]:
        t='rumpf_'+k if len(k)==1 else 'arm_'+k; Q=N.X[t]; n=N.norm(Q,N.SG[t]); uv=Z['uv_'+k]; i0,i1,j0,j1=Z['box_'+k]
        md=bpy.data.materials.new('druck_'+k); md.use_nodes=True; nt=md.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=bpy.data.images.load(D+'decal_%s.png'%('arm' if len(k)>1 else 'front' if k=='v' else 'back')); ti.extension='CLIP'
        nt.links.new(ti.outputs['Color'],b.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'],b.inputs['Alpha']); b.inputs['Roughness'].default_value=0.85; b.inputs['Specular IOR Level'].default_value=0.05
        try: md.surface_render_method='BLENDED'
        except Exception: pass
        obj('druck_'+k,[gitter((Q+n*0.0007)[i0:i1,j0:j1],uv[i0:i1,j0:j1],richt(Q,N.SG[t]))],md)
if not GREY and os.path.exists(D+'nacken.png'):   # Nackenband und Druck innen
    Q=N.X['rumpf_h']; n=N.norm(Q,1); i0,i1=int(N.F['i0']),int(N.F['i1']); a=np.r_[np.cumsum(np.linalg.norm(np.diff(Q[::-1],axis=0),axis=2),0)[::-1],np.zeros((1,Q.shape[1]))]; r0=int(np.argmin(np.abs(a[:,(i0+i1)//2]-0.055))); I=Q-n*0.0050; bx=0.125; xc=0.5*(Q[-1,i0,0]+Q[-1,i1,0])
    md=bpy.data.materials.new('druck_n'); md.use_nodes=True; nt=md.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=bpy.data.images.load(D+'nacken.png'); ti.extension='EXTEND'; nt.links.new(ti.outputs['Color'],b.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'],b.inputs['Alpha']); b.inputs['Roughness'].default_value=0.9; b.inputs['Specular IOR Level'].default_value=0.03
    try: md.surface_render_method='BLENDED'
    except Exception: pass
    uvn=np.stack([(Q[...,0]-xc)/(2*bx)+0.5,1-a/0.05],-1); obj('druck_n',[gitter(I[r0:,i0+3:i1-2],uvn[r0:,i0+3:i1-2],not richt(Q,1))],md)
print('Dreiecke',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
bpy.ops.export_scene.gltf(filepath=D+'tee.glb',export_format='GLB',export_image_format='AUTO')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP','64')); sc.cycles.use_denoising=True; sc.view_settings.view_transform='Standard'; EX=float(os.environ.get('EXPO','0.0')); sc.view_settings.exposure=EX
sc.render.resolution_x=840; sc.render.resolution_y=980; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; wn=w.node_tree.nodes; wl=w.node_tree.links; bg=wn['Background']; bg.inputs[0].default_value=(0.9,0.9,0.92,1); bg.inputs[1].default_value=1.0
bg2=wn.new('ShaderNodeBackground'); bg2.inputs[0].default_value=(1,1,1,1); bg2.inputs[1].default_value=2**(-EX); lp=wn.new('ShaderNodeLightPath'); mx=wn.new('ShaderNodeMixShader'); wl.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); wl.new(bg.outputs[0],mx.inputs[1]); wl.new(bg2.outputs[0],mx.inputs[2]); wl.new(mx.outputs[0],wn['World Output'].inputs[0])
piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv)
for n_,(rot,e) in {'key':((50,0,-35),3.0),'fill':((60,0,145),2.2),'top':((35,0,-10),3.4)}.items():
    L=bpy.data.lights.new(n_,'SUN'); L.energy=e; L.angle=math.radians(20); o=bpy.data.objects.new(n_,L); sc.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]; o.parent=piv
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=float(os.environ.get('ORT','1.25')); cam.parent=piv; cam.location=(0,-3,float(os.environ.get('CAMZ','0'))+3*math.tan(math.radians(8))); cam.rotation_euler=(math.radians(82),0,0)
bpy.ops.wm.save_as_mainfile(filepath=D+'scene.blend')
