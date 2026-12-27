# Cap mit gebogenem Schirm (Folie 39): Geometrie in Metern, Front = -Y, oben = +Z.
# 6-Panel-Krone (strukturierte Front), Knopf, gebogener Schirm. Schreibt cap_geo.npz und cap_geo.json.
import numpy as np, json, os
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
_E=lambda k,v: float(os.environ.get(k,v)); A=_E('CAP_A',0.094); BF=_E('CAP_BF',0.104); BB=_E('CAP_BB',0.099); H=float(os.environ.get('CAP_H','0.118'))          # halbe Breite, halbe Tiefe vorn/hinten, Kronenhöhe
NP,NS=288,96
phi=np.linspace(-np.pi,np.pi,NP+1)              # phi=0 Front Mitte
s=1-(1-np.linspace(0,1,NS+1))**1.35             # dichter zum Scheitel
def _gl(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def crown(ph,ss):
    c=np.cos(ph); n=_E('CAP_N',2.25)+float(os.environ.get('CAP_FRONT_N','1.05'))*np.clip(c,0,1)**1.5-float(os.environ.get('CAP_BACK_N','0.42'))*_gl(-c)    # Front voller, flachere Frontplatte (strukturiert)
    rho=(1-ss**n)**(1/n)
    b=np.where(c>0,BF,BB)
    x=A*rho*np.sin(ph); y=-b*rho*c+0.004*ss**2   # Scheitel minimal nach hinten
    z=H*ss
    return np.stack([x,y,z],-1)
PH,SS=np.meshgrid(phi,s)
P=crown(PH,SS)
# Panels leicht gewölbt zwischen den Nähten (Stoffspannung), Nähte liegen tiefer
_bul=float(os.environ.get('CAP_PUFF','0.0016'))*np.abs(np.sin(3*PH))**0.8*np.sin(np.pi*np.clip(SS,0,1)*0.95)**0.6*_gl((1-SS)/0.12)
_r=np.linalg.norm(P[...,:2],axis=-1,keepdims=True); P[...,:2]+=P[...,:2]/np.maximum(_r,1e-6)*_bul[...,None]
# Echter Stoff ist nie ganz glatt: weiche Dellen und feiner Nahtzug (CAP_NATUR = Staerke, 0 = aus)
_nat=_E('CAP_NATUR',0)
if _nat:
    _rg=np.random.default_rng(37); _zz=H*SS*1000; _d=np.zeros_like(PH)
    for f,w,am in ((2,150,.16),(3,110,.13),(5,60,.07)):       # Umfangswellen, Hoehenwelle mm, mm
        for _ in range(3): _d+=am/1.7*np.sin(f*PH+_rg.uniform(0,6.28)+_rg.uniform(-1,1)*2)*np.sin(2*np.pi*_zz/w*_rg.uniform(.8,1.25)+_rg.uniform(0,6.28))
    _k=np.round(PH/(np.pi/3)); _dn=(PH-_k*np.pi/3)*A*1000*np.sqrt(np.clip(1-SS**2,0,1)); _ph=_k*2.1+np.where(_dn>0,1.3,0)
    _w=_zz+1.6*np.sin(_zz/11+_k*1.7); _za=.55+.45*np.sin(_zz/17+_k*2.9+_ph)
    _d+=.30*np.where(np.abs(np.abs(PH)-np.pi)<.5,.35,1)*_za*np.sin(2*np.pi*_w/8.5+_ph+np.abs(_dn)*.10)*np.exp(-np.abs(_dn)/7)*(1-np.exp(-(_dn/1.4)**2))
    for f0,z0,am in ((2.45,34,-.8),(-2.75,52,-.6),(-2.2,24,.5)): _d+=am*np.exp(-(((np.mod(PH-f0+np.pi,2*np.pi)-np.pi)/.30)**2+((_zz-z0)/17)**2))      # weiche Dellen hinten, ungleich
    _d*=_gl(_zz/9)*_gl((1-SS)/.22)*(1-.88*np.exp(-(np.abs(PH)/.62)**4))   # Saum, Knopf und versteifte Front ruhig
    P[...,:2]+=P[...,:2]/np.maximum(np.linalg.norm(P[...,:2],axis=-1,keepdims=True),1e-6)*(_d*_nat*np.clip(1-SS**2,.05,1)**.5)[...,None]/1000; P[...,2]+=_d*_nat*SS/1000
# Umfang und Bogenlänge je Höhe für die Textur
circ=[float(np.sum(np.linalg.norm(np.diff(P[i],axis=0),axis=1))) for i in range(NS+1)]
seg=np.linalg.norm(np.diff(P[:,NP//2],axis=0),axis=1); arc=np.concatenate([[0],np.cumsum(seg)])
# Schirm
AL=np.radians(float(os.environ.get('CAP_BRIM_AL','74'))); bu=np.linspace(0,1,121); bph=-AL+2*AL*bu
base=crown(bph,np.zeros_like(bph))
LB=_E('CAP_LB',0.077); BN=_E('CAP_BIEGE_N',2.6); EX=2/float(os.environ.get('CAP_BRIM_P','2.0')); _t=bph/AL*np.pi/2     # Schirmkante: durchgehend runde Zunge (Superellipse), an den Enden buendig mit der Krone
_e=np.stack([(A*np.sin(AL)+0.0015)*np.sign(np.sin(_t))*np.abs(np.sin(_t))**EX, base[0 if base.ndim==3 else slice(None),...][...,1].max()-(BF+LB+base[...,1].max())*np.clip(np.cos(_t),0,1)**EX, 0*_t],-1)
rad=np.stack([np.sin(bph),-np.cos(bph),0*bph],-1); _d=_e-base*np.array([1,1,0]); L=np.linalg.norm(_d,axis=1); d=_d/np.maximum(L[:,None],1e-6)
bt=np.linspace(0,1,41)
inset=0.0024*np.clip(1-L/LB*2.2,0,1)**1.5; L=L+0                     # Schirmenden 3,5 mm in die Kronenwand: enden bündig im Band
base=base-inset[:,None]*rad
BP=base[None]+bt[:,None,None]*L[None,:,None]*d[None]
dist=bt[:,None]*L[None,:]/LB                                   # 0 am Kronenansatz .. 1 vorne an der Kante; an den Enden bleibt der Schirm angesetzt
BP[...,2]+=-float(os.environ.get('CAP_BEND','7.5'))*BP[...,0]**2*(1-(1-np.clip(dist,0,1))**BN)-float(os.environ.get('CAP_TILT','0.013'))*dist**1.3+0.0036   # Schirmdicke liegt über der Kronenkante (Solidify nach unten), sonst hängt sie 3,6 mm darunter heraus
# Schnittteil des Schirms: flach abgewickelt (mm), damit der Stoff wie zugeschnitten liegt
_f=1-(1-np.clip(dist,0,1))**BN; _k=2*float(os.environ.get('CAP_BEND','7.5'))*_f; _xx=np.abs(BP[...,0])
_ab=np.where(_k*_xx>1e-4,(_xx*np.sqrt(1+(_k*_xx)**2)+np.arcsinh(_k*_xx)/np.maximum(_k,1e-6))/2,_xx)*np.sign(BP[...,0])
FLACH=np.stack([_ab,-BP[...,1]],-1)*1000; FLACH-=FLACH.min((0,1))-4; GR=FLACH.max((0,1))+4
edge=BP[-1]; edge_len=float(np.sum(np.linalg.norm(np.diff(edge,axis=0),axis=1)))
np.savez(D+'cap_geo.npz',crown=P,phi=phi,s=s,brim=BP,flach=FLACH,flach_mm=GR,bu=bu,bt=bt)
json.dump({'s':s.tolist(),'circ':circ,'arc':arc.tolist(),'bu':bu.tolist(),'bL':L.tolist(),'brim_edge_len':edge_len,'H':H},open(D+'cap_geo.json','w'))
print('Krone Umfang unten %.3f m, Bogen vorn %.3f m, Schirm max %.3f m, Kante %.3f m'%(circ[0],arc[-1],L.max(),edge_len))
