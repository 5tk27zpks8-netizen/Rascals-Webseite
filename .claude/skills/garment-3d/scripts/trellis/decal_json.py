# Decal-Abbildung Welt(x,z) -> Katalogpixel je Seite aus dem Silhouetten-Fit (proj3) + Druckbox
import numpy as np, json, sys
from PIL import Image
D=sys.argv[1].rstrip('/')+'/'
V=np.load(D+'V.npy'); out={}
for SIDE,SG in (('front',-1),('back',1)):
    try: box=np.load(D+'printbox_'+SIDE+'.npy')
    except FileNotFoundError: continue
    cat=np.array(Image.open(D+SIDE+'_rgba.png')); ys,xs=np.where(cat[...,3]>127); cb=(xs.min(),xs.max(),ys.min(),ys.max())
    sx,sz,dx,dz=json.load(open(D+'fit_'+SIDE+'.json'))
    x=V[:,0]*(-SG); z=V[:,2]
    out[SIDE]=dict(SG=SG,cx=float((cb[0]+cb[1])/2+dx),cz=float((cb[2]+cb[3])/2+dz),mx=float((x.max()+x.min())/2),mz=float((z.max()+z.min())/2),
        bx=float((cb[1]-cb[0])/(x.max()-x.min())*sx),bz=float((cb[3]-cb[2])/(z.max()-z.min())*sz),x0=int(box[0]),x1=int(box[1]),y0=int(box[2]),y1=int(box[3]))
    print(SIDE,'bx %.0f bz %.0f'%(out[SIDE]['bx'],out[SIDE]['bz']),box)
json.dump(out,open(D+'decal.json','w'))
