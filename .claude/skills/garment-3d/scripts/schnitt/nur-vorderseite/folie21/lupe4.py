import cv2,numpy as np,sys
d=sys.argv[1]; g=lambda n: cv2.imread(d+'/browser-gross-%d.png'%n)
z=lambda i,x,y,w,h: cv2.resize(i[y:y+h,x:x+w],(1000,650),interpolation=3)
cv2.imwrite('w.png',np.vstack([np.hstack([z(g(0),590,190,500,325),z(g(4),590,190,500,325)]),np.hstack([z(g(2),620,1000,500,325),z(g(6),740,210,300,195)])]))
