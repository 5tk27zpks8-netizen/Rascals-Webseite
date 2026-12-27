import sys; from PIL import Image
d=sys.argv[1]; g=lambda i:i.point(lambda v:min(255,int((v/255)**.5*255)))
o=Image.new('RGB',(2100,2100))
for n,(i,b) in enumerate(((0,(560,180,1140,760)),(1,(560,180,1140,760)),(1,(860,180,1440,760)),(2,(560,180,1140,760)),(4,(560,180,1140,760)),(4,(860,560,1440,1140)),(0,(500,950,1180,1530)),(2,(560,950,1140,1530)),(0,(320,360,740,780)))): o.paste(g(Image.open(f'{d}/browser-gross-{i}.png').convert('RGB').crop(b)).resize((700,700),3),((n%3)*700,(n//3)*700))
o.save('n.png')
