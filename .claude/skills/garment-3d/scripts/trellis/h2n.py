# Höhenkarte (height.png, 16 bit) -> Tangentenraum-Normalenkarte (normal.jpg, glTF/OpenGL: +Y = v aufwärts)
# Entspricht dem bisherigen Blender-Bump (Strength 0.35, Distance 2 mm) bei ~991 Texel/m.
import sys, numpy as np, cv2
from PIL import Image
D=sys.argv[1].rstrip('/')+'/'
h=np.array(Image.open(D+'height.png')).astype(np.float32)/65535.
K=0.35*0.002*991.0*(float(sys.argv[2]) if len(sys.argv)>2 else 1.0)  # Steigung pro Höheneinheit und Texel
gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8.; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8.  # d/dSpalte, d/dZeile
nx=-K*gx; ny=K*gy  # Zeile nach unten = v nach unten -> Vorzeichen für +v
n=np.dstack([nx,ny,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
Image.fromarray(((n*0.5+0.5)*255).round().astype(np.uint8)).save(D+'normal.jpg',quality=90)
print('normal.jpg', 'Neigung p99 %.3f'%np.percentile(np.hypot(nx,ny),99))
