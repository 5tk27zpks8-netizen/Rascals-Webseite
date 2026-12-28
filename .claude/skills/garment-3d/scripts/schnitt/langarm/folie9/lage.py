# Folie 9: beide Ansichten unverändert auf die Arbeitsfläche 1088x1024 legen (Faktor 1,94)
import cv2,numpy as np
I=cv2.imread('../kfol/9_11.png'); S=1.94
for n,cx,y0 in (('front',207.5,11),('back',562.5,10)):
    tx,ty=544-S*cx,60-S*y0; np.save('lage_'+n+'.npy',[S,tx,ty]); R=cv2.warpAffine(I,np.float32([[S,0,tx],[0,S,ty]]),(1088,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); cv2.imwrite('roh_'+n+'.png',R)
