import sys; from PIL import Image
D=sys.argv[1]; f=lambda i,g=.55: i.convert('RGB').point(lambda v:min(255,int((v/255)**g*255)))
o=Image.new('RGB',(2500,1900)); L=lambda n: Image.open(D+'/browser-gross-%d.png'%n)
for k,n in enumerate((1,2,6)): o.paste(f(L(n).crop((340,150,1340,1560))).resize((825,1163),3),(k*830,0))
for k,(n,b) in enumerate([(0,(400,500,600,700)),(1,(980,500,1180,700)),(4,(1080,500,1280,700))]): o.paste(f(L(n).crop(b)).resize((720,720),3),(k*830,1175))
o.save('z.png')
