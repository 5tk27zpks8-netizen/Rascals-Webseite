import sys; from PIL import Image
D=sys.argv[1]; L=lambda n: Image.open(D+'/browser-gross-%d.png'%n).convert('RGB'); W,H=L(0).size
o=Image.new('RGB',(2600,1700),'white'); 
c_=Image.open(D+'/katalog-original.png').convert('RGB'); c_=c_.resize((660,int(c_.height*660/c_.width)),3); o.paste(c_,(0,0)); c_=Image.open(D+'/katalog-original.png').convert('RGB').crop((390,410,890,910)).resize((725,725),3); o.paste(c_,(0,950))
for n,i in enumerate((0,1,2,4,6)): q=L(i); s=850/H; w=int(W*s); c=q.resize((w,850),3).crop((w//2-310,0,w//2+310,850)); o.paste(c,(730+(n%3)*620,(n//3)*850))
o.save(D+'/uebersicht.png'); o.save('q.png')
g=lambda i:i.point(lambda v:min(255,int((v/255)**.55*255)))
o=Image.new('RGB',(2100,2100))
for n,(i,b) in enumerate(((0,(560,180,1140,760)),(1,(560,180,1140,760)),(1,(860,280,1440,860)),(2,(560,180,1140,760)),(4,(560,180,1140,760)),(4,(240,280,820,860)),(0,(500,1100,1180,1780)),(2,(560,1100,1140,1680)),(0,(900,320,1320,740)))): o.paste(g(L(i).crop(b)).resize((700,700),3),((n%3)*700,(n//3)*700))
o.save(D+'/nah-aufgehellt.png'); o.save('n.png')
