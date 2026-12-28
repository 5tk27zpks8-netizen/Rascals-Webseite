# Folie 44: Vorderansicht auf die Arbeitsfläche 1088x1024 legen (Faktor 0,92); eine Rückansicht gibt es im Katalog nicht
import cv2,numpy as np
I=cv2.imread('../alle/44_11.png'); S=.92; tx,ty=544-S*473.,40-S*64.
np.save('lage_front.npy',[S,tx,ty]); R=cv2.warpAffine(I,np.float32([[S,0,tx],[0,S,ty]]),(1088,1024),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=(255,255,255)); R[:120,810:]=255; cv2.imwrite('roh_front.png',R)
