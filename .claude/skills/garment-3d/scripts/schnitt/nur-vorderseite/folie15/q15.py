import sys; from PIL import Image
D=sys.argv[1]; L=lambda n: Image.open(D+'/browser-gross-%d.png'%n).convert('RGB'); W,H=L(0).size; print(W,H)
o=Image.new('RGB',(2400,1700),'white'); k=Image.open(D+'/katalog.png').convert('RGB').crop((150,30,930,960)); o.paste(k.resize((712,850)),(0,0))
for n,i in enumerate((0,1,2,4,6)): q=L(i); s=850/H; x,y=((n+1)%3)*800,((n+1)//3)*850; o.paste(q.resize((int(W*s),850)),(x,y))
o.save('q.png')
