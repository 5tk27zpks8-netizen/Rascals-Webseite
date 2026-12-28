# Folie 10: beide Ansichten auf die Arbeitsfläche 1088x1024 legen (Faktor 2,08)
import cv2,numpy as np
I=cv2.imread('../alle/10_11.png')[...,:3]; S=2.08
for n,cx,y0 in (('front',208.3,0),('back',573.2,0)):
    tx,ty=544-S*cx,14-S*y0; np.save('lage_'+n+'.npy',[S,tx,ty]); R=cv2.warpAffine(I,np.float32([[S,0,tx],[0,S,ty]]),(1088,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); cv2.imwrite('roh_'+n+'.png',R)
    V=cv2.resize((np.clip((R.astype(float)-8)/110,0,1)**.7*255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    for q in range(0,1088,50):
        for k in (0,1): L=((q*2,0),(q*2,2048)) if k else ((0,q*2),(2176,q*2)); cv2.line(V,*L,(0,200,255) if q%100==0 else (90,110,90),1)
        if q%100==0: cv2.putText(V,str(q),(q*2+2,12),0,.45,(0,255,0),1); cv2.putText(V,str(q),(2,q*2-2),0,.45,(0,255,0),1); cv2.putText(V,str(q),(1088,q*2-2),0,.45,(0,255,0),1)
    cv2.imwrite('ra_'+n+'.png',V)
