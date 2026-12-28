import sys; from PIL import Image
d=sys.argv[1]; q=lambda i:Image.open(d+'/browser-gross-%d.png'%i).convert('RGB'); G=float(sys.argv[2]) if len(sys.argv)>2 else .6
g=lambda i,b: i.crop(b).resize((1000,750),3).point(lambda v:min(255,int((v/255)**G*255)))
o=Image.new('RGB',(2000,1500)); o.paste(g(q(0),(690,190,1010,430)),(0,0)); o.paste(g(Image.open('katalog-original.png').convert('RGB'),(410,40,710,265)),(1000,0)); o.paste(g(q(1),(690,190,1010,430)),(0,750)); o.paste(g(q(2),(780,190,1100,430)),(1000,750)); o.save('l.png')
