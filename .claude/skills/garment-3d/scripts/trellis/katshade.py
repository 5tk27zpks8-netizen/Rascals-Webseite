# Schattierung (Falten, Nähte) aus den Katalogfotos als Verhältnisbild: mittlere Frequenzen, ohne Druck, Kordeln, Hintergrund
import numpy as np, cv2, os
from PIL import Image
D=os.environ['GARMENT_WORK'].rstrip('/')+'/'
for s in ('front','back'):
    c=np.array(Image.open(D+s+'.png').convert('RGB')).astype(np.float32); L=c.mean(-1); hsv=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_RGB2HSV)
    a=np.array(Image.open(D+s+'_rgba.png').split()[-1])>127
    m=cv2.erode(a.astype(np.uint8),np.ones((7,7),np.uint8))>0
    pr=np.load(D+'printmask_'+s+'.npy')>0.5; bad=cv2.dilate(pr.astype(np.uint8),np.ones((15,15),np.uint8))>0
    if s=='front': bad[165:520,455:510]=1; bad[165:520,560:612]=1; bad[128:174,498:578]=1
    rgb_hi=(c.max(-1)>105)|((c[...,0]-c[...,2])>18); bad|=cv2.dilate((rgb_hi&m).astype(np.uint8),np.ones((9,9),np.uint8))>0
    w=(m&~bad).astype(np.float32); g=lambda x,q: cv2.GaussianBlur(x,(0,0),q)
    lo=g(L*w,26)/np.maximum(g(w,26),1e-3); fi=g(L*w,1.0)/np.maximum(g(w,1.0),1e-3)
    r=np.log(np.clip(fi+2,3,None)/np.clip(lo+2,3,None)); sw=g((w>0.5).astype(np.float32),4); sw=np.clip((sw-0.5)*2,0,1)
    md=np.median(L[w>0]); lo2=np.log(np.clip(g(L*w,22)/np.maximum(g(w,22),1e-3)+2,3,None)/(md+2)); np.save(D+'katlow_'+s+'.npy',(np.clip(lo2,-0.6,0.6)*np.clip(g(m.astype(np.float32),6)*1.0,0,1)).astype(np.float32))
    r=np.clip(r,-0.9,0.7)*sw; np.save(D+'katshade_'+s+'.npy',r.astype(np.float32)); print(s,'Streuung %.3f'%r[w>0].std(),'maskiert %.2f'%(1-w[m].mean()))
    Image.fromarray((np.clip(0.5+r*0.6,0,1)*255).astype(np.uint8)).save(D+'katshade_'+s+'.png')
