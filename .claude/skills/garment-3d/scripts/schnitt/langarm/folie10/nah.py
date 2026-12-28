import sys; from PIL import Image
D=sys.argv[1]; L=lambda n: Image.open(D+'/browser-gross-%d.png'%n).convert('RGB'); print(L(0).size)
g=lambda i:i.point(lambda v:min(255,int((v/255)**1.0*255)))
B=((0,(560,180,1120,600)),(0,(1080,860,1500,1175)),(0,(620,1100,1180,1520)),(1,(700,180,1260,600)),(1,(900,300,1460,720)),(2,(540,180,1100,600)),(2,(480,1180,1040,1600)),(4,(560,180,1120,600)),(6,(560,1100,1120,1520)))
o=Image.new('RGB',(2520,1890))
for n,(i,b) in enumerate(B): o.paste(g(L(i).crop(b)).resize((840,630),3),((n%3)*840,(n//3)*630))
o.save(D+'/nah-aufgehellt.png'); o.save('n.png')
