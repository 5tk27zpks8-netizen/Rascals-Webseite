import cv2,numpy as np,sys
d=sys.argv[1]; g=lambda n: cv2.imread(d+'/browser-gross-%d.png'%n); h=lambda i:(255*np.clip(i/255.*1.6,0,1)**.45).astype(np.uint8)
z=lambda i,x,y,w,q: cv2.resize(h(i[y:y+q,x:x+w]),(1000,650),interpolation=3)
print(g(0).shape,[round(float(np.median(g(0)[y-12:y+12,x-12:x+12])),1) for x,y in ((800,560),(640,700),(900,1100))])
cv2.imwrite('w.png',np.vstack([np.hstack([z(g(0),480,180,640,416),z(g(4),480,180,640,416)]),np.hstack([z(g(2),620,200,640,416),z(g(0),480,950,640,416)]),np.hstack([z(g(1),900,250,500,325),z(g(4),480,950,640,416)])]))
