# Rückenfoto des Katalogs auf dieselbe Arbeitsfläche, nur für den Vergleich
import cv2,numpy as np
p=cv2.imread('fh.png'); s=.9*.935; M=np.float32([[s,0,533-487.5*s],[0,s,48+55*.9-27*s]]); cv2.imwrite('katalog-hinten.png',cv2.warpAffine(p,M,(1088,1024),flags=cv2.INTER_AREA,borderValue=(255,255,255)))
