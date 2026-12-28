from PIL import Image
import sys
d=sys.argv[1]; A=[Image.open('ang%d.png'%i).convert('RGB') for i in range(8)]
o=Image.new('RGB',(840*4,980*2),'white')
for i,a in enumerate(A): o.paste(a,((i%4)*840,(i//4)*980)); a.save(d+'/ang%d.png'%i)
o.save(d+'/8-winkel.jpg',quality=92)
c=Image.new('RGB',(1900,2000),'white')
for k,(f,a) in enumerate((('front',0),('back',4))): c.paste(Image.open(f+'.png').convert('RGB').crop((90,30,930,990)).resize((875,1000),3),(0,k*1000)); c.paste(A[a].crop((20,20,820,960)).resize((851,1000),3),(960,k*1000))
c.save(d+'/vergleich.jpg',quality=93)
