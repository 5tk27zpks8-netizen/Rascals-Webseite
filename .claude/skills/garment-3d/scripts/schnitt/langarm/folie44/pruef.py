import sys; from PIL import Image; import numpy as np
D=sys.argv[1]; g=float(sys.argv[2]) if len(sys.argv)>2 else .55
L=lambda n: Image.open(D+'/browser-gross-%d.png'%n).convert('RGB'); f=lambda i: i.point(lambda v:min(255,int((v/255)**g*255)))
def zu(i,box):   # auf gleiche Höhe
    return i.crop(box).resize((900,900),3)
K=Image.open('front.png').convert('RGB'); R=Image.open('back.png').convert('RGB')
def bb(a,x0,x1,y0,y1): m=np.array(a.crop((x0,y0,x1,y1))).min(2)<110; y=np.where(m.sum(1)>4)[0]; x=np.where(m.sum(0)>4)[0]; return x0+x[0],y0+y[0],x0+x[-1],y0+y[-1]
o=Image.new('RGB',(2560,1900),'white'); 
for n,(k,i) in enumerate(((K,L(0)),(R,L(4)))):
    for m,q in enumerate((k,i)):
        b=bb(q,*((100,1000,40,960) if m==0 else (100,1580,200,1500))); s=930/(b[3]-b[1]); c=f(q.crop((b[0]-6,b[1]-6,b[2]+7,b[3]+7))); c=c.resize((int(c.width*s),int(c.height*s)),3); o.paste(c,(m*1280+(1280-c.width)//2 if 0 else m*1000,n*950))
o=o.crop((0,0,2000,1900)); o.save('w.png')
