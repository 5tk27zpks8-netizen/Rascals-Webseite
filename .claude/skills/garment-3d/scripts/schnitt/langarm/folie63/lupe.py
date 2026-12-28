# Lupe: python3 lupe.py winkel höhe x y z maßstab -> z.png
import sys,numpy as np,cv2; a=[float(v) for v in sys.argv[1:7]]; sys.argv=sys.argv[:1]; from hv import bild; cv2.imwrite('z.png',bild(a[0],a[1],np.array(a[2:5]),a[5],1000,800))
