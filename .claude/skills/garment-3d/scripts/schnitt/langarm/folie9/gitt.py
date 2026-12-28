import cv2,numpy as np,sys
def crop(n,x0,y0,x1,y1,k,st=20,g=1.0):
    a=cv2.imread(n+'.png').astype(np.float32)[y0:y1,x0:x1]; lo,hi=np.percentile(a,1),np.percentile(a,99); a=((a-lo)/(hi-lo)).clip(0,1)**g*255; a=cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC).clip(0,255).astype(np.uint8)
    for x in range((x0+st-1)//st*st,x1,st): X=int((x-x0)*k); cv2.line(a,(X,0),(X,a.shape[0]),(80,200,80) if x%100 else (0,0,255),1); cv2.putText(a,str(x),(X+1,10),0,.35,(0,0,255),1)
    for y in range((y0+st-1)//st*st,y1,st): Y=int((y-y0)*k); cv2.line(a,(0,Y),(a.shape[1],Y),(80,200,80) if y%100 else (0,0,255),1); cv2.putText(a,str(y),(1,Y+10),0,.35,(0,0,255),1)
    return a
n,x0,y0,x1,y1,k,st,o=sys.argv[1:]; cv2.imwrite(o,crop(n,*map(int,(x0,y0,x1,y1)),float(k),int(st)))
