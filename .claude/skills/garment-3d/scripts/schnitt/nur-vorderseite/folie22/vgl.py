# Vergleichsbild: Katalogfoto (freigestellt) neben Modell, gleicher Hintergrund, gleich groß
from PIL import Image; import numpy as np, sys, cv2
from scipy.ndimage import distance_transform_edt as edt
def teil(a,m): y=np.where(m.sum(1)>3)[0]; x=np.where(m.sum(0)>3)[0]; return a[y[0]:y[-1]+1,x[0]:x[-1]+1],m[y[0]:y[-1]+1,x[0]:x[-1]+1]
G=np.array(Image.open('ang0.png').convert('RGB'))[5,5].astype(np.float32); o=np.zeros((2200,2360,3),np.float32)+G
for n,p in enumerate((None,'ang0.png','ang4.png','ang1.png')):
    if p is None:
        a=np.array(Image.open('fv.png').convert('RGB')).astype(np.float32); from scipy.ndimage import binary_fill_holes,binary_erosion; m=binary_erosion(np.array(Image.open('fvm.png'))>127,iterations=3); m=m.astype(np.float32)
    else: a=np.array(Image.open(p).convert('RGB')).astype(np.float32); m=(np.abs(a-G).sum(2)>30); l,s=cv2.connectedComponentsWithStats(m.astype(np.uint8))[1:3]; m=binary_fill_holes(l==1+int(np.argmax(s[1:,4]))).astype(np.float32)
    a,m=teil(a,m); k=960/a.shape[0]; w=int(a.shape[1]*k); a=cv2.resize(a,(w,960),interpolation=cv2.INTER_CUBIC); m=cv2.GaussianBlur(cv2.resize(m,(w,960)),(0,0),.7)[...,None]; x=(n%2)*1180+(1180-w)//2; y=(n//2)*1100+70; o[y:y+960,x:x+w]=a*(m if p is None else 1)+o[y:y+960,x:x+w]*((1-m) if p is None else 0)
Image.fromarray(o.clip(0,255).astype(np.uint8)).save(sys.argv[1],quality=93)
