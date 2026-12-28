import cv2,numpy as np
a=cv2.imread('p3/browser-gross-0.png'); b=cv2.imread('p3/browser-gross-4.png'); c=cv2.imread('p3/browser-gross-1.png'); d=cv2.imread('p3/browser-gross-2.png')
f=lambda i,y,x,s=330: cv2.resize(i[y:y+s,x:x+s],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
cv2.imwrite('z4.png',np.hstack([f(a,190,760),f(b,170,760),f(c,480,1000),f(d,480,680)]))
