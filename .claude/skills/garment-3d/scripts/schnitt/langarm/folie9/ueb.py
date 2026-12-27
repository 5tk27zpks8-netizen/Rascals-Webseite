import sys; from PIL import Image
D=sys.argv[1]; L=lambda n: Image.open(D+'/browser-gross-%d.png'%n).convert('RGB'); W,H=L(0).size
o=Image.new('RGB',(3000,1700),'white')
for n,k in enumerate(('katalog','katalog-hinten')): o.paste(Image.open(D+'/%s.png'%k).convert('RGB').crop((60,20,1030,990)).resize((850,850),3),(0,n*850))
for n,i in enumerate((0,1,2,4,6)): q=L(i); s=850/H; w=int(W*s); c=q.resize((w,850),3).crop((w//2-355,0,w//2+355,850)); o.paste(c,(855+(n%3)*712,(n//3)*850))
o.save(D+'/uebersicht.png'); o.save('q.png')
