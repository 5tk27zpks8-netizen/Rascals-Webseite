# Hoodie vorn: weiße Buchstaben + gleichmäßige rote Kontur (Twill-Stil), aus dem Katalogfoto rekonstruiert
import numpy as np, cv2, sys, os
sys.path.insert(0,'/tmp/claude-0/s/711765397658/scratchpad')
from PIL import Image
from vectorize import smooth_fill
D='/tmp/claude-0/s/711765397658/scratchpad/hd/'; M=8
rgb=np.array(Image.open(D+'front.png').convert('RGB')).astype(np.float32)/255.; pm=np.load(D+'printmask_front.npy')
hsv=cv2.cvtColor((rgb*255).astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)
white=(pm>0.5)&(hsv[...,2]>170)&(hsv[...,1]<70)
# Kordel vor dem ersten S (Spalten ~484-504): weiße Fläche horizontal schließen
band=np.zeros_like(white); band[285:445,478:510]=True
cl=cv2.morphologyEx(white.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((1,35),np.uint8))>0
white=white|(band&cl)
white=white|(band&(cv2.morphologyEx(white.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0))
white=cv2.morphologyEx(white.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8))>0
n,l,st,_=cv2.connectedComponentsWithStats(white.astype(np.uint8)); keep=np.isin(l,[i for i in range(1,n) if st[i,4]>=40]); white&=keep
# Konturbreite: Abstand der Druckpixel (ohne Weiß) zur weißen Fläche
dt=cv2.distanceTransform((~white).astype(np.uint8),cv2.DIST_L2,5)
ring=(pm>0.5)&~white&(dt<8)
w=2.2  # Katalog-Nahaufnahme: dünne Kante, ~0,6 der gemessenen (Chroma-Unschärfe verbreitert); print('Konturbreite px (1024er)',round(w,2))
ring2=(pm>0.5)&~white&(dt<6); sat=hsv[...,1]*(hsv[...,2]>60); red_px=rgb[ring2]; ss_=sat[ring2]; r_=rgb[pm>0.5]; rr_=r_[:,0]-(r_[:,1]+r_[:,2])/2; RED=r_[rr_>=np.percentile(rr_,99.5)].mean(0)
# dünne Kontur verliert im JPEG (Chroma halbe Auflösung) Sättigung: Vereinsrot aus der vollflächigen Helmfarbe desselben Fotos
_b=np.array(Image.open(D+'back.png').convert('RGB')).astype(np.float32)/255.; _r=_b[np.load(D+'printmask_back.npy')>0.5]; _rr=_r[:,0]-(_r[:,1]+_r[:,2])/2
RED=_r[_rr>=np.percentile(_rr,80)].mean(0)
WHITE=np.percentile(rgb[cv2.erode(white.astype(np.uint8),np.ones((3,3),np.uint8))>0],70,axis=0)
WHITE=np.full(3,WHITE.mean())  # Rosastich kommt vom Rot-Übersprechen im JPEG: neutral bei gemessener Helligkeit
RED=RED*np.array([0.72,0.80,0.90]); WHITE=WHITE*np.array([0.90,0.86,0.86])  # Katalog gemessen: Kontur dunkler, Weiß leicht gebrochen
print('Weiß',(WHITE*255).round(),'Rot',(RED*255).round())
yy,xx=np.where(white); x0,x1,y0,y1=xx.min()-10,xx.max()+11,yy.min()-10,yy.max()+11
crop=white[y0:y1,x0:x1].astype(np.float32)
big=cv2.GaussianBlur(cv2.resize(crop,(crop.shape[1]*M,crop.shape[0]*M),interpolation=cv2.INTER_CUBIC),(0,0),M*0.4)
fill=smooth_fill(big>0.5,M,float(os.environ.get('PF_SM','1.4')))
# Blockschrift: Konturen auf gerade Segmente ziehen (Douglas-Peucker), Ecken danach leicht runden
EPS=float(os.environ.get('PF_EPS','0.95'))
cs,hi=cv2.findContours((fill>0.5).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
SS=4; canv=np.zeros((fill.shape[0]*SS//2,fill.shape[1]*SS//2),np.uint8)
ap=[(cv2.approxPolyDP(c,EPS*M,True).astype(np.float32)*SS/2).round().astype(np.int32) for c in cs]
for i,c in enumerate(ap):
    cv2.drawContours(canv,ap,i,255 if hi[0][i][3]<0 else 0,-1,cv2.LINE_8,hi,0)
fill=cv2.resize(canv.astype(np.float32)/255.,(fill.shape[1],fill.shape[0]),interpolation=cv2.INTER_AREA)
fill=np.clip((cv2.GaussianBlur(fill,(0,0),M*0.14)-0.5)*2.2+0.5,0,1)
print('Konturen',len(cs),'Punkte',sum(len(c) for c in ap))
# Buchstaben nach dem Katalogfoto nachgezeichnet (Folie 7, Pixel im 1024er Bild), scharfe College-Ecken, Kontur mit Gehrung
LT=[[[(342,340),(380,323),(391,330),(391,365),(380,379),(388,398),(393,395.5),(393,412.5),(377,419),(365.5,384),(360.5,386.5),(360.5,410),(366,408),(366,423.5),(345,433),(345,418.5),(348.5,416),(346.5,354),(342,355.5)],
     [(360.5,346.5),(376.5,340),(376.5,365),(360.5,371)]],
    [[(419.5,311.5),(439.5,307.5),(454,378),(460,376),(460,394.5),(435.5,399),(435.5,384),(438.5,383),(437,373),(421,376.5),(419,386.5),(423.5,385.5),(423.5,402),(400.5,409.5),(400.5,393),(405.5,391)],[(429.5,334),(434.5,360),(424,362)]],
    [[(477,300),(506,299),(515,306),(515,324),(500.5,324),(500.5,314.5),(482,315.5),(482,337.5),(506,335),(515.5,344),(515.5,378.5),(507,388),(477,390),(467.5,382),(467.5,366),(482,364),(482,374.5),(500.5,372.5),(500.5,350.5),(477,353),(467.5,345.5),(467.5,311)]],
    [[(533,297),(563,297),(573,306.5),(573,324),(557,324),(557,313),(538.5,313),(538.5,370.5),(557,370.5),(557,360),(572,360),(572,377.5),(563.5,387),(533,387),(523.5,377.5),(523.5,306.5)]],
    [[(599.5,300.5),(619.5,303),(633.5,379),(638,380),(638,397),(614,392.5),(614,376),(618,376.5),(617,367.5),(600,365),(598.5,373),(602.5,374),(602.5,389.5),(584.5,389),(584.5,370)],[(608.5,325),(614.5,352),(603.5,350.5)]],
    [[(646,308.5),(669.5,315),(669.5,331),(664.5,330),(664.5,387.5),(677,391),(676.5,379),(690,385),(690,412.5),(646,399.5),(646,382),(651,383.5),(651,325.5),(646,324)]],
    [[(707,328.5),(730,338.5),(739,352),(739,369),(725.5,363),(725.5,353),(711.5,345.5),(711.5,367.5),(728,375),(737,389),(737,422.5),(728,431),(706,420.5),(697.5,408),(697.5,388.5),(711,394.5),(711,405.5),(724.5,412),(724.5,391),(706,382),(697.5,368),(697.5,335)]]]
def offs(P,d):   # Polygon um d nach außen versetzen, Ecken auf Gehrung (begrenzt)
    P=np.array(P,float); n=len(P); A=0.5*sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n)); sg=1 if A>0 else -1; out=[]
    for i in range(n):
        e0=P[i]-P[i-1]; e1=P[(i+1)%n]-P[i]; e0/=np.linalg.norm(e0); e1/=np.linalg.norm(e1); n0=np.array([e0[1],-e0[0]])*sg; n1=np.array([e1[1],-e1[0]])*sg
        m=n0+n1; m/=max(np.linalg.norm(m),1e-6); out.append(P[i]+m*d/max(m@n0,0.45))
    return np.array(out)
def rast(PP,col):
    for Q in PP: cv2.fillPoly(cv_,[np.round((np.array(Q)-[x0,y0])*M*16*AA).astype(np.int32)],col,cv2.LINE_8,4)
AA=2; Hc,Wc=crop.shape[0]*M*AA,crop.shape[1]*M*AA; cv_=np.zeros((Hc,Wc),np.uint8)
for L in LT: rast([L[0]],255); rast(L[1:],0)
fill=cv2.resize(cv_.astype(np.float32)/255.,(Wc//AA,Hc//AA),interpolation=cv2.INTER_AREA)
OW=float(os.environ.get('PF_W','2.1')); cv_=np.zeros((Hc,Wc),np.uint8)
for L in LT: rast([offs(L[0],OW)],255)
for L in LT:
    for h_ in L[1:]:
        q=offs(h_,-min(OW,1.5))
        if cv2.contourArea(np.array(h_,np.float32))> 90: rast([q],0)
outl=cv2.resize(cv_.astype(np.float32)/255.,(Wc//AA,Hc//AA),interpolation=cv2.INTER_AREA)
alpha=np.maximum(fill,outl)
col=RED[None,None]*(1-fill[...,None])+WHITE[None,None]*fill[...,None]
rgba=np.dstack([col/1.2,alpha])  # Albedo-Skala wie Stoff-Komposit
Image.fromarray((np.clip(rgba,0,1)*255).round().astype(np.uint8),'RGBA').save(D+'decal_front.png')
np.save(D+'printbox_front.npy',np.array([x0,x1,y0,y1]))
print('Decal',rgba.shape,'Box',x0,x1,y0,y1)
