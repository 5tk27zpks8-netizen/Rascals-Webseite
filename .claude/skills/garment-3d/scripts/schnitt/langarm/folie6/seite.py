import numpy as np,cv2,sys,hv
ce=np.array([0,.03,.44]); B=[hv.bild(w,5.4 if w!=180 else 0,ce,1600,760,560) for w in (90,180,0)]
cv2.imwrite(sys.argv[1],np.hstack(B).astype(np.uint8))
