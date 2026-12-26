# Rückenmotiv als Decal: freigestelltes Katalogmotiv (assets-src/motive, Folie 64) in die gemessene Druckbox
# des Produktfotos einpassen. Aufruf: print_back.py <motiv.png> [Seite=back]
import numpy as np, os, sys
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; SIDE=sys.argv[2] if len(sys.argv)>2 else 'back'; M=10
pm=np.load(D+'printmask_'+SIDE+'.npy'); ys,xs=np.where(pm>0.5); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
logo=Image.open(sys.argv[1]).convert('RGBA'); a=np.array(logo); ly,lx=np.where(a[...,3]>20)
logo=logo.crop((lx.min(),ly.min(),lx.max()+1,ly.max()+1))
arr=np.array(logo.resize(((x1-x0)*M,(y1-y0)*M),Image.LANCZOS)).astype(np.float32); arr[...,:3]/=1.2
Image.fromarray(arr.round().clip(0,255).astype(np.uint8),'RGBA').save(D+'decal_'+SIDE+'.png')
np.save(D+'printbox_'+SIDE+'.npy',np.array([x0,x1,y0,y1]))
print('Motiv',logo.size,'Box',x0,x1,y0,y1,'Seitenverh. Motiv %.2f Box %.2f'%(logo.size[0]/logo.size[1],(x1-x0)/(y1-y0)))
