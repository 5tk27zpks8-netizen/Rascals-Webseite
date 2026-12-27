# Arbeitsflächen aus dem Katalogfoto, Druck als eigenes hochauflösendes Abziehbild, Stoff darunter aufgefüllt
import numpy as np, cv2, json
from PIL import Image
I=np.array(Image.open('../k17_6.png').convert('RGB')).astype(np.float32); W,H=1088,1024
ge=lambda A,dx: cv2.warpAffine(A,np.float32([[1,0,dx],[0,1,-25]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
J={}
for n,dx,(x0,x1),box in (('front',156.,(0,724),(436,278,582,360)),('back',-538.5,(724,1448),(846,200,1306,482))):
    q=I.copy(); q[:,:x0]=I[5,5]; q[:,x1:]=I[5,5]; q=ge(q,dx); lum=q.mean(-1); m=(lum<158).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    k,l,s,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(s[1:,4])).astype(np.uint8); ff=np.zeros((H+2,W+2),np.uint8); inv=m.copy(); cv2.floodFill(inv,ff,(0,0),1); m=np.where((inv==0)|(m>0),1,0).astype(np.uint8)
    bx=[box[0]+dx,box[1]-25,box[2]+dx,box[3]-25]; b0=[int(np.floor(bx[0])),int(bx[1]),int(np.ceil(bx[2])),int(bx[3])]; P=np.zeros((H,W),np.float32)
    r=q[b0[1]:b0[3],b0[0]:b0[2]]; Y=r.mean(-1); base=cv2.GaussianBlur(np.minimum(Y,70),(0,0),12); a=np.clip((Y-base-9)/(205-base-9),0,1); P[b0[1]:b0[3],b0[0]:b0[2]]=a
    np.save('printmask_'+n+'.npy',P); d=cv2.dilate((P>0.10).astype(np.uint8),cv2.getStructuringElement(2,(9,9)))
    w=((d==0)&(cv2.erode(m,np.ones((9,9)))>0)).astype(np.float32); g=lambda A,s_: cv2.GaussianBlur(A*w[...,None],(0,0),s_)/np.maximum(cv2.GaussianBlur(w,(0,0),s_),1e-3)[...,None]
    s1=cv2.GaussianBlur(w,(0,0),7); t=np.clip((s1-0.05)/0.25,0,1)[...,None]; lo=g(q,7)*t+g(q,26)*(1-t)
    dy=300 if n=='back' else 190; hp=q-cv2.GaussianBlur(q,(0,0),7); hp=np.roll(hp,-dy,0); dw=cv2.GaussianBlur(d.astype(np.float32),(0,0),1.5)[...,None]; leer=q*(1-dw)+(lo+hp)*dw
    Image.fromarray(np.clip(q,0,255).astype(np.uint8)).save(n+'.png'); Image.fromarray(np.dstack([np.clip(q,0,255),m*255]).astype(np.uint8)).save(n+'_rgba.png'); Image.fromarray(np.clip(leer,0,255).astype(np.uint8)).save(n+'_leer.png')
    # Abziehbild: 5-fach, Kante nachgeschärft, Risse und Flecken des Originals bleiben
    f=5; R=cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_LANCZOS4); A=cv2.resize(a,None,fx=f,fy=f,interpolation=cv2.INTER_LANCZOS4); A=cv2.GaussianBlur(A,(0,0),2.3); lok=cv2.GaussianBlur(cv2.dilate(A,np.ones((11,11))),(0,0),6); dick=cv2.dilate(cv2.morphologyEx((A>0.5).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(19,19))),np.ones((31,31))); thr=0.42 if n=='front' else np.where(cv2.GaussianBlur(dick.astype(np.float32),(0,0),4)>0.5,0.44,0.56); A2=np.clip((A-thr*np.clip(lok,.25,1))/(0.22*np.clip(lok,.25,1))+0.5,0,1)*np.clip(lok*1.8,0,1)
    voll=(A>0.62).astype(np.float32); gw=lambda s_: cv2.GaussianBlur(R*voll[...,None],(0,0),s_)/np.maximum(cv2.GaussianBlur(voll,(0,0),s_),1e-4)[...,None]; vb=cv2.GaussianBlur(voll,(0,0),3); cre=np.median(R[voll>0],0); print(n,'Creme',cre)
    C=gw(3)*np.clip(vb*3,0,1)[...,None]+cre*(1-np.clip(vb*3,0,1))[...,None]; C=C+(C-cv2.GaussianBlur(C,(0,0),8))*0.35; C=np.clip(C*(1.07 if n=='back' else 1.02),0,255); ring=cv2.GaussianBlur(cv2.dilate(A2.astype(np.float32),cv2.getStructuringElement(2,(17,17))),(0,0),2.0)*0.42; A3=np.maximum(A2,ring); C=C*(A2/np.maximum(A3,1e-3))[...,None]+np.array([14.,13,13])*(1-A2/np.maximum(A3,1e-3))[...,None]; A2=A3
    Image.fromarray(np.dstack([np.clip(C,0,255),A2*255]).astype(np.uint8)).save('decal_'+n+'.png'); J[n]=dict(x0=b0[0]-.5,y0=b0[1]-.5,x1=b0[2]-.5,y1=b0[3]-.5)
json.dump(J,open('decal.json','w'))
v=np.hstack([np.array(Image.open(n)) for n in ('front_leer.png','back_leer.png')]); Image.fromarray((255*(v/255.)**.6).astype(np.uint8)).save('b.png')
o=Image.new('RGB',(2300,1900),(58,58,58)); k=Image.open('decal_back.png'); o.paste(k,(0,0),k); k=Image.open('decal_front.png'); o.paste(k,(0,1430),k); o.save('b2.png')
