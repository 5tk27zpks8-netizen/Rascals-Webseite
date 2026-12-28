# Rückenmotiv als Decal: freigestelltes Katalogmotiv (assets-src/motive, Folie 64) in die gemessene Druckbox
# des Produktfotos einpassen. Aufruf: print_back.py <motiv.png> [Seite=back]
import numpy as np, os, sys
from PIL import Image
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'; SIDE=sys.argv[2] if len(sys.argv)>2 else 'back'; M=10
pm=np.load(D+'printmask_'+SIDE+'.npy'); ys,xs=np.where(pm>0.5); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
logo=Image.open(sys.argv[1]).convert('RGBA'); a=np.array(logo); ly,lx=np.where(a[...,3]>20)
logo=logo.crop((lx.min(),ly.min(),lx.max()+1,ly.max()+1))
import cv2
la=np.array(logo).astype(np.float32); A_=la[...,3]>127; Lw=la[...,:3].mean(-1); sat=la[...,:3].max(-1)-la[...,:3].min(-1)
white=A_&(Lw>200)&(sat<40); inner=A_&~white
dout=cv2.distanceTransform(A_.astype(np.uint8),cv2.DIST_L2,5)
rim=np.median(dout[inner&(cv2.dilate(white.astype(np.uint8),np.ones((3,3),np.uint8))>0)])
keep=float(os.environ.get('HD_RIM_KEEP','0.22'))   # Katalog: dünner weißer Rand statt Sticker-Kante
din=cv2.distanceTransform((~inner).astype(np.uint8),cv2.DIST_L2,5)
la[...,3]=np.clip(cv2.GaussianBlur((inner|(white&(din<=rim*keep))).astype(np.float32),(0,0),0.8)*255,0,255)
logo=Image.fromarray(la.astype(np.uint8),'RGBA'); print('Rand %.1f px -> %.1f px'%(rim,rim*keep))
arr=np.array(logo.resize(((x1-x0)*M,(y1-y0)*M),Image.LANCZOS)).astype(np.float32); arr[...,:3]/=1.2
st_=((arr[...,:3].max(-1)-arr[...,:3].min(-1))>18)[...,None]; arr[...,:3]=np.where(st_,np.clip(arr[...,:3]*0.98-10,0,255),arr[...,:3])   # Rot/Navy satter (Katalog gemessen)
Image.fromarray(arr.round().clip(0,255).astype(np.uint8),'RGBA').save(D+'decal_'+SIDE+'.png')
np.save(D+'printbox_'+SIDE+'.npy',np.array([x0,x1,y0,y1]))
print('Motiv',logo.size,'Box',x0,x1,y0,y1,'Seitenverh. Motiv %.2f Box %.2f'%(logo.size[0]/logo.size[1],(x1-x0)/(y1-y0)))
