# Diagnose: welches Netzteil liegt in der Seitenansicht wo (Teil, Reihe, Spalte, Neigung)
import numpy as np, bpy, sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector
F=np.load('form.npz'); i0,i1=int(F['i0']),int(F['i1']); NS=int(F['NS'])
V=[];T=[];I=[]
for k,n in enumerate(['rumpf_v','rumpf_h','kragen']):
    X=F['kragen'].transpose(1,0,2) if n=='kragen' else F[n+'_X']; r,c=X.shape[:2]; b=len(V); V+=X.reshape(-1,3).tolist()
    cs=range(c if n=='kragen' else c-1)
    for i in range(r-1):
        for j in cs:
            if n!='kragen' and i==r-2 and 0: continue
            j2=(j+1)%c; T.append((b+i*c+j,b+i*c+j2,b+(i+1)*c+j2,b+(i+1)*c+j)); I.append((k,i-(r-1) if k<2 else i,j))
B=BVHTree.FromPolygons(V,T); e=np.arctan(.15); d=Vector((np.cos(e),0,-np.sin(e))); W=400
im=np.full((W,W,3),235,np.uint8)
ys=np.linspace(.05,-.075,W); zs=np.linspace(.55,.425,W); rep={}
for a,z in enumerate(zs):
    for b,y in enumerate(ys):
        h=B.ray_cast(Vector((-.6,y,z+.6*np.tan(e)*0.79)),d)
        if h[0] is None: continue
        k,i,j=I[h[2]]; n=np.array(h[1]); 
        if n.dot(np.array(d))>0: n=-n
        up=n[2]; g=int(np.clip(120+110*up,0,255)); im[a,b]=[(g,g//2,g//2),(g//2,g,g//2),(g//2,g//2,g)][k]
        if up<0.1 and k<2: rep.setdefault((k,i,j),[0,0,0]); rep[(k,i,j)][0]+=1; rep[(k,i,j)][1:]=[round(float(up),2),(a,b)]
from PIL import Image; Image.fromarray(im).resize((1000,1000),0).save('z.png')
for q in sorted(rep,key=lambda q:-rep[q][0])[:25]: print(q,rep[q])
