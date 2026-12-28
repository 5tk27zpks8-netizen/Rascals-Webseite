# Innen am Nacken nur die Nahtlinie des Kragens wie im Foto (kein Druck, kein Etikett); 250 x 50 mm
import numpy as np, cv2
W,H=2500,500; y=np.arange(H)[:,None]*np.ones((1,W)); A=np.zeros((H,W,4),np.float32); g=lambda m,s: np.exp(-0.5*((y-m)/s)**2)
A[...,:3]=np.where(y[...,None]<50,58,8); A[...,3]=255*np.maximum(0.45*g(18,9),0.75*g(86,7)); cv2.imwrite('nacken.png',A.clip(0,255).astype(np.uint8))
