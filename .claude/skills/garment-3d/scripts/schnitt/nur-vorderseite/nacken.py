# Nackenband (gesteppt) und Druck innen, wie im Katalogfoto zu sehen; 250 x 50 mm
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W,H=2500,500; A=np.zeros((H,W,4),np.float32); r=np.random.default_rng(0); y=np.arange(H)[:,None]; x=np.arange(W)[None]
b=(y>8)&(y<95); A[...,:3]=np.where(b[...,None],np.array([30,37,58])*(1+0.10*np.sin((x+y)*2*np.pi/14))[...,None],0); A[...,3]=b*255.
for yy in (24,80): d=(np.abs(y-yy)<4)&((x%34)<24); A[d]=(58,66,88,255)
A[...,3]=cv2.GaussianBlur(A[...,3],(0,0),1.5)
f=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf',190); im=Image.new('L',(1400,300),0); d=ImageDraw.Draw(im); X=20
for ch in 'RASCALS L': d.text((X,30),ch,font=f,fill=255); X+=d.textlength(ch,font=f)+(34 if ch!=' ' else 40)
t=np.array(im)[:, :int(X)]; ys=np.where(t.max(1)>0)[0]; t=t[ys[0]:ys[-1]+1]; t=cv2.resize(t,(640,96),interpolation=cv2.INTER_AREA).astype(np.float32); n=cv2.GaussianBlur(r.normal(0,1,t.shape).astype(np.float32),(0,0),2); n/=n.std(); t*=np.clip(0.92+0.10*n,0,1)
y0,x0=175,W//2-320; A[y0:y0+96,x0:x0+640,3]=t; A[160:290,x0-20:x0+660,:3]=(102,102,101)
Image.fromarray(A.clip(0,255).astype(np.uint8)).save('nacken.png')
