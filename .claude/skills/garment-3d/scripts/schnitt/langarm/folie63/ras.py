import cv2,numpy as np,sys
def crop(n,x0,y0,x1,y1,k,st,lo=10,hi=60,g=.7):
    a=cv2.imread('roh_%s.png'%n).astype(np.float32).mean(2)[y0:y1,x0:x1]; a=(np.clip((a-lo)/(hi-lo),0,1)**g*255); a=cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC).clip(0,255).astype(np.uint8); a=cv2.cvtColor(a,cv2.COLOR_GRAY2BGR); b=a.copy()
    for x in range((x0+st-1)//st*st,x1,st): X=int((x-x0+.5)*k); cv2.line(b,(X,0),(X,a.shape[0]),(70,170,70) if x%50 else (0,0,255),1); cv2.putText(a,str(x),(X+1,12),0,.42,(0,0,255),1)
    for y in range((y0+st-1)//st*st,y1,st): Y=int((y-y0+.5)*k); cv2.line(b,(0,Y),(a.shape[1],Y),(70,170,70) if y%50 else (0,0,255),1); cv2.putText(a,str(y),(1,Y+12),0,.42,(0,0,255),1)
    return cv2.addWeighted(a,.6,b,.4,0)
if __name__=='__main__': n=sys.argv[1]; v=[int(q) for q in sys.argv[2:8]]; h=[float(q) for q in sys.argv[8:]]; cv2.imwrite('ras.png',crop(n,*v,*h))
