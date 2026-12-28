import numpy as np,cv2; from PIL import Image; from scipy.ndimage import gaussian_filter1d
src=open('form.py').read(); i=src.index('# ---- Raster'); exec(src[:i])
g=lambda q:(255*(np.clip(q/110.,0,1))**.6).astype(np.uint8); W=cv2.resize(g(cv2.imread('front.png').astype(np.float32)),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
for k in ('hem','sideL','sideR','armL','armR','cufL','cufR','outL','outR','inL','inR','shL','shR','neck','topf'): cv2.polylines(W,[np.round((C(F[k])(np.linspace(0,1,200))*2+.5)*16).astype(np.int32)],False,(0,200,0) if k[:3] not in('arm','inL','inR') else (0,120,255),1,cv2.LINE_AA,4)
for k,f in (('neck',(255,120,0)),('topb',(255,0,255))): cv2.polylines(W,[np.round((C(mir(B[k],c))(np.linspace(0,1,200))*2+.5)*16).astype(np.int32)],False,f,1,cv2.LINE_AA,4)
cv2.imwrite('n1.png',W[100:1820,180:1960])
