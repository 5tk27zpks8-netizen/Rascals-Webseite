# Cap mit gebogenem Schirm (Folie 39): Geometrie in Metern, Front = -Y, oben = +Z.
# 6-Panel-Krone (strukturierte Front), Knopf, gebogener Schirm. Schreibt cap_geo.npz und cap_geo.json.
import numpy as np, json, os
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
A=0.094; BF=0.104; BB=0.099; H=float(os.environ.get('CAP_H','0.104'))          # halbe Breite, halbe Tiefe vorn/hinten, Kronenhöhe
NP,NS=288,96
phi=np.linspace(-np.pi,np.pi,NP+1)              # phi=0 Front Mitte
s=1-(1-np.linspace(0,1,NS+1))**1.35             # dichter zum Scheitel
def crown(ph,ss):
    c=np.cos(ph); n=2.25+float(os.environ.get('CAP_FRONT_N','1.05'))*np.clip(c,0,1)**1.5    # Front voller, flachere Frontplatte (strukturiert)
    rho=(1-ss**n)**(1/n)
    b=np.where(c>0,BF,BB)
    x=A*rho*np.sin(ph); y=-b*rho*c+0.004*ss**2   # Scheitel minimal nach hinten
    z=H*ss*(1-float(os.environ.get('CAP_BACK_LOW','0.14'))*np.clip(-c,0,1)**1.2*np.sin(np.pi*np.clip(ss,0,1))**0.6)   # hinten flacher abfallend
    return np.stack([x,y,z],-1)
PH,SS=np.meshgrid(phi,s)
P=crown(PH,SS)
# Panels leicht gewölbt zwischen den Nähten (Stoffspannung), Nähte liegen tiefer
_bul=float(os.environ.get('CAP_PUFF','0.0016'))*np.abs(np.sin(3*PH))**0.8*np.sin(np.pi*np.clip(SS,0,1)*0.95)**0.6
_r=np.linalg.norm(P[...,:2],axis=-1,keepdims=True); P[...,:2]+=P[...,:2]/np.maximum(_r,1e-6)*_bul[...,None]
# Umfang und Bogenlänge je Höhe für die Textur
circ=[float(np.sum(np.linalg.norm(np.diff(P[i],axis=0),axis=1))) for i in range(NS+1)]
seg=np.linalg.norm(np.diff(P[:,NP//2],axis=0),axis=1); arc=np.concatenate([[0],np.cumsum(seg)])
# Schirm
AL=np.radians(float(os.environ.get('CAP_BRIM_AL','74'))); bu=np.linspace(0,1,121); bph=-AL+2*AL*bu
base=crown(bph,np.zeros_like(bph))
LB=0.074; L=LB*np.clip(np.cos(bph/AL*np.pi/2),0,1)**float(os.environ.get('CAP_BRIM_EXP','0.72'))
rad=np.stack([np.sin(bph),-np.cos(bph),0*bph],-1); RW=float(os.environ.get('CAP_BRIM_RAD','0.36')); d=RW*rad+(1-RW)*np.array([0,-1,0]); d/=np.linalg.norm(d,axis=1,keepdims=True)
bt=np.linspace(0,1,41)
inset=0.0035*np.clip(1-L/LB*2.2,0,1)**1.5                     # Schirmenden 3,5 mm in die Kronenwand: enden bündig im Band
base=base-inset[:,None]*rad
BP=base[None]+bt[:,None,None]*L[None,:,None]*d[None]
dist=bt[:,None]*L[None,:]/LB                                   # 0 am Kronenansatz .. 1 vorne an der Kante; an den Enden bleibt der Schirm angesetzt
BP[...,2]+=-float(os.environ.get('CAP_BEND','4.0'))*BP[...,0]**2*np.clip(dist*1.4,0,1)-float(os.environ.get('CAP_TILT','0.019'))*dist**1.3+0.0036   # Schirmdicke liegt über der Kronenkante (Solidify nach unten), sonst hängt sie 3,6 mm darunter heraus
edge=BP[-1]; edge_len=float(np.sum(np.linalg.norm(np.diff(edge,axis=0),axis=1)))
np.savez(D+'cap_geo.npz',crown=P,phi=phi,s=s,brim=BP,bu=bu,bt=bt)
json.dump({'s':s.tolist(),'circ':circ,'arc':arc.tolist(),'bu':bu.tolist(),'bL':L.tolist(),'brim_edge_len':edge_len,'H':H},open(D+'cap_geo.json','w'))
print('Krone Umfang unten %.3f m, Bogen vorn %.3f m, Schirm max %.3f m, Kante %.3f m'%(circ[0],arc[-1],L.max(),edge_len))
