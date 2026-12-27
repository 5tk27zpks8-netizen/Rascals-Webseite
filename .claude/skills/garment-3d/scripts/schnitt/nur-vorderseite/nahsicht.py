from PIL import Image, ImageDraw
import sys
d=sys.argv[1]; L=[(0,(300,320,560,560)),(0,(940,160,1220,420)),(1,(900,160,1180,420)),(1,(1000,640,1220,960)),(2,(640,1280,1060,1540)),(2,(700,220,1040,520)),(2,(760,740,1040,1060)),(4,(380,1100,1300,1500))]
o=Image.new('RGB',(2400,1300)); 
for n,(i,b) in enumerate(L):
    m=Image.open(f'{d}/browser-gross-{i}.png').convert('RGB').crop(b).point(lambda v:min(255,int((v/255)**.5*255))); k=min(596/m.width,646/m.height); o.paste(m.resize((int(m.width*k),int(m.height*k)),3),((n%4)*600,(n//4)*650))
o.save('n.png')
