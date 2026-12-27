# Cap mit gebogenem Schirm (Folie 39): Geometrie in Metern, Front = -Y, oben = +Z.
# 6-Panel-Krone (strukturierte Front), Knopf, gebogener Schirm. Schreibt cap_geo.npz und cap_geo.json.
import numpy as np, json, os
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
A=0.094; BF=0.104; BB=0.099; H=float(os.environ.get('CAP_H','0.118'))          # halbe Breite, halbe Tiefe vorn/hinten, Kronenhöhe
NP,NS=288,96
phi=np.linspace(-np.pi,np.pi,NP+1)              # phi=0 Front Mitte
s=1-(1-np.linspace(0,1,NS+1))**1.35             # dichter zum Scheitel
def _gl(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def crown(ph,ss):
    c=np.cos(ph); n=2.25+float(os.environ.get('CAP_FRONT_N','1.05'))*np.clip(c,0,1)**1.5-float(os.environ.get('CAP_BACK_N','0.42'))*_gl(-c)    # Front voller, flachere Frontplatte (strukturiert)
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
# Umfang und Bogenlänge je Höhe für die Textur
circ=[float(np.sum(np.linalg.norm(np.diff(P[i],axis=0),axis=1))) for i in range(NS+1)]
seg=np.linalg.norm(np.diff(P[:,NP//2],axis=0),axis=1); arc=np.concatenate([[0],np.cumsum(seg)])
# Schirm
AL=np.radians(float(os.environ.get('CAP_BRIM_AL','74'))); bu=np.linspace(0,1,121); bph=-AL+2*AL*bu
base=crown(bph,np.zeros_like(bph))
LB=0.077; EX=2/float(os.environ.get('CAP_BRIM_P','2.0')); _t=bph/AL*np.pi/2     # Schirmkante: durchgehend runde Zunge (Superellipse), an den Enden buendig mit der Krone
_e=np.stack([(A*np.sin(AL)+0.0015)*np.sign(np.sin(_t))*np.abs(np.sin(_t))**EX, base[0 if base.ndim==3 else slice(None),...][...,1].max()-(BF+LB+base[...,1].max())*np.clip(np.cos(_t),0,1)**EX, 0*_t],-1)
rad=np.stack([np.sin(bph),-np.cos(bph),0*bph],-1); _d=_e-base*np.array([1,1,0]); L=np.linalg.norm(_d,axis=1); d=_d/np.maximum(L[:,None],1e-6)
bt=np.linspace(0,1,41)
inset=0.0024*np.clip(1-L/LB*2.2,0,1)**1.5; L=L+0                     # Schirmenden 3,5 mm in die Kronenwand: enden bündig im Band
base=base-inset[:,None]*rad
BP=base[None]+bt[:,None,None]*L[None,:,None]*d[None]
dist=bt[:,None]*L[None,:]/LB                                   # 0 am Kronenansatz .. 1 vorne an der Kante; an den Enden bleibt der Schirm angesetzt
BP[...,2]+=-float(os.environ.get('CAP_BEND','7.5'))*BP[...,0]**2*(1-(1-np.clip(dist,0,1))**2.6)-float(os.environ.get('CAP_TILT','0.013'))*dist**1.3+0.0036   # Schirmdicke liegt über der Kronenkante (Solidify nach unten), sonst hängt sie 3,6 mm darunter heraus
# Schnittteil des Schirms: flach abgewickelt (mm), damit der Stoff wie zugeschnitten liegt
_f=1-(1-np.clip(dist,0,1))**2.6; _k=2*float(os.environ.get('CAP_BEND','7.5'))*_f; _xx=np.abs(BP[...,0])
_ab=np.where(_k*_xx>1e-4,(_xx*np.sqrt(1+(_k*_xx)**2)+np.arcsinh(_k*_xx)/np.maximum(_k,1e-6))/2,_xx)*np.sign(BP[...,0])
FLACH=np.stack([_ab,-BP[...,1]],-1)*1000; FLACH-=FLACH.min((0,1))-4; GR=FLACH.max((0,1))+4
edge=BP[-1]; edge_len=float(np.sum(np.linalg.norm(np.diff(edge,axis=0),axis=1)))
np.savez(D+'cap_geo.npz',crown=P,phi=phi,s=s,brim=BP,flach=FLACH,flach_mm=GR,bu=bu,bt=bt)
json.dump({'s':s.tolist(),'circ':circ,'arc':arc.tolist(),'bu':bu.tolist(),'bL':L.tolist(),'brim_edge_len':edge_len,'H':H},open(D+'cap_geo.json','w'))
print('Krone Umfang unten %.3f m, Bogen vorn %.3f m, Schirm max %.3f m, Kante %.3f m'%(circ[0],arc[-1],L.max(),edge_len))
