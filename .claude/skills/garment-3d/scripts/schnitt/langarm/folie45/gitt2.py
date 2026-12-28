import cv2,numpy as np,sys
def crop(n,x0,y0,x1,y1,k,st,lo=14,hi=50):
    a=cv2.imread('roh_%s.png'%n).astype(np.float32).mean(2)[y0:y1,x0:x1]; a=(np.clip((a-lo)/(hi-lo),0,1)*255); a=cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC).clip(0,255).astype(np.uint8); a=cv2.cvtColor(a,cv2.COLOR_GRAY2BGR)
    for x in range((x0+st-1)//st*st,x1,st): X=int((x-x0+.5)*k); cv2.line(a,(X,0),(X,a.shape[0]),(70,170,70) if x%50 else (0,0,255),1); cv2.putText(a,str(x),(X+1,10),0,.38,(0,0,255),1)
    for y in range((y0+st-1)//st*st,y1,st): Y=int((y-y0+.5)*k); cv2.line(a,(0,Y),(a.shape[1],Y),(70,170,70) if y%50 else (0,0,255),1); cv2.putText(a,str(y),(1,Y+10),0,.38,(0,0,255),1)
    return a
A=crop('front',420,50,690,205,6,10); B=crop('back',420,50,690,115,6,10); cv2.imwrite('kr.png',np.vstack([A,B]))
A=np.hstack([crop('front',245,140,315,350,5,10),crop('front',785,140,855,350,5,10),crop('back',255,140,325,350,5,10),crop('back',775,140,845,350,5,10)]); cv2.imwrite('arm.png',A)
A=np.vstack([np.hstack([crop('front',140,780,330,940,5,10),crop('front',760,780,950,940,5,10)]),np.hstack([crop('back',180,780,330,940,5,10),crop('back',760,780,990,940,5,10)])]); cv2.imwrite('cuf.png',A)
