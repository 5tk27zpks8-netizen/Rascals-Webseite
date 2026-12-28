import sys
from PIL import Image
o=Image.new('RGB',(2250,1240),'white'); d=sys.argv[1]; x=[0,750,1500,0,750]
for k,(n,b) in enumerate([(6,(740,180,960,400)),(2,(690,180,910,400)),(0,(640,180,1040,400)),(4,(640,180,1040,400)),(1,(640,180,1040,400))]):
    im=Image.open(d+'/browser-gross-%d.png'%n).convert('RGB').crop(b); im=im.resize((750,round(im.height*750/im.width)),3); o.paste(im,((k%3)*750,(k//3)*790))
o.save('z.png')
