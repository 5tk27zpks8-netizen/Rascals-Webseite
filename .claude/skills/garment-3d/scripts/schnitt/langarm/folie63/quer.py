# Querschnitte des Rumpfs (links) und Seitenprofil des Kragens (rechts) -> z.png
import numpy as np, cv2
f=np.load('form.npz'); v,h=f['rumpf_v_X'],f['rumpf_h_X']; I=np.full((1100,2200,3),255,np.uint8)
def L(P,c,s,o,pt=0):
    q=np.round((P*[s,-s]+o)*16).astype(int); cv2.polylines(I,[q],False,c,1,cv2.LINE_AA,4)
    if pt: [cv2.circle(I,tuple(a),20,c,-1,cv2.LINE_AA,4) for a in q]
for n,r in enumerate((0,40,90,140)): L(v[r][:,:2],(200,0,0),1900,(650,150+n*270),1); L(h[r][:,:2],(0,0,200),1900,(650,150+n*270),1)
o=(1900,2600); k=f['kragen']; g=228
L(f['seam'][:,1:],(0,0,0),4600,o)
for j in (0,3,5,8,10): L(k[:,j,1:],(150,150,150),4600,o)
L(v[120:,95,1:],(200,0,0),4600,o); L(h[120:,95,1:],(0,0,200),4600,o)
cv2.imwrite('z.png',I)
for r in (0,40,90):
    d=np.diff(v[r],axis=0); w=np.degrees(np.unwrap(np.arctan2(d[:,1],d[:,0]))); print(r,'x',v[r,::6,0].round(3)[:14]); print('  y',v[r,::6,1].round(3)[:14]); print('  Winkel',w[::6].round(0)[:14])
