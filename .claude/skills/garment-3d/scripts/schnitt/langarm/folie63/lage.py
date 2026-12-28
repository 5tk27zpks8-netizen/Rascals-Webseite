# Folie 63: nur das Rückenfoto. Die Bilddatei hat 1179 Pixel, ist aber aus 157 Pixeln vergrößert (Blöcke von 7,51 Pixeln).
# Zurück auf das echte Raster, dann weich auf die Arbeitsfläche 1088x1024
import cv2,numpy as np
SK,CX,OY=.80,587.,20.; Yv=lambda y: 40+(np.asarray(y,float)-OY)*SK; Xv=lambda x: 544+(np.asarray(x,float)-CX)*SK
if __name__=='__main__':
    I=cv2.imread('../alle/63_8.png',-1)[...,:3]; k=1179/157.; n=cv2.resize(I,(157,157),interpolation=cv2.INTER_AREA).astype(np.float32); cv2.imwrite('nativ.png',n.clip(0,255).astype(np.uint8))
    L=cv2.resize(n,None,fx=8,fy=8,interpolation=cv2.INTER_CUBIC); L=cv2.GaussianBlur(L,(0,0),2.2); yy,xx=np.mgrid[0:1024,0:1088].astype(np.float32); f=lambda p: ((p+.5)/k*8-.5).astype(np.float32)
    bg=n[2,2]; R=cv2.remap(L,f((xx-544)/SK+CX),f((yy-40)/SK+OY),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=tuple(float(v) for v in bg)); cv2.imwrite('roh_back.png',R.clip(0,255).astype(np.uint8))
