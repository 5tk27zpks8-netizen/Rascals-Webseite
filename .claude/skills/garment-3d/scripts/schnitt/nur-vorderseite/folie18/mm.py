import sys; from PIL import Image
g=lambda i,b: i.crop(b).resize((1000,1000),3).point(lambda v:min(255,int((v/255)**.65*255)))
q=Image.open(sys.argv[1]+'/browser-gross-0.png').convert('RGB'); s=973/546.; ox=353-s; oy=219-3*s-6; b=(185,0,385,200)
o=Image.new('RGB',(2000,1000)); o.paste(g(q,(int(b[0]*s+ox),int(b[1]*s+oy),int(b[2]*s+ox),int(b[3]*s+oy))),(0,0)); o.paste(g(Image.open('katalog-original.png').convert('RGB'),b),(1000,0)); o.save('m.png')
