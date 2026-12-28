# Folie 8: beide Ansichten unverändert auf die Arbeitsfläche 1088x1024 legen (Faktor 2,55)
import cv2,numpy as np
I=cv2.imread('../kfol/8_9.png'); S=2.55
for n,cx,y0 in (('front',157.5,1.5),('back',454.,4.5)):
    tx,ty=544-S*cx,62-S*y0; np.save('lage_'+n+'.npy',[S,tx,ty]); R=cv2.warpAffine(I,np.float32([[S,0,tx],[0,S,ty]]),(1088,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); cv2.imwrite('roh_'+n+'.png',R)
