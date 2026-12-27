import sys
from PIL import Image
g=lambda im,b,k=4: Image.open(im).convert('L').crop(b).point(lambda v:min(255,int(v*k))).resize((700,700))
o=Image.new('L',(2100,1400)); q=sys.argv[1]+'/browser-gross-'
for i,(n,b,k) in enumerate(((0,(1090,690,1170,770),6),(1,(1000,700,1100,800),6),(2,(700,200,1000,500),4),(6,(690,560,930,800),4),(4,(600,190,760,350),4),(1,(900,190,1060,350),4))): o.paste(g(q+'%d.png'%n,b,k),(i%3*700,i//3*700))
o.save('n2.png')
