from PIL import Image
import sys
A=[int(x) for x in (sys.argv[1] if len(sys.argv)>1 else '0,1,2,7,4,5').split(',')]
o=Image.new('RGB',(840*3,980*((len(A)+2)//3)),'white')
for n,a in enumerate(A): o.paste(Image.open('ang%d.png'%a).convert('RGB'),((n%3)*840,(n//3)*980))
o.save('z.png')
c=Image.new('RGB',(2100,2000),'white')
for k,(f,a) in enumerate((('front',0),('back',4))): c.paste(Image.open(f+'.png').convert('RGB').crop((90,30,930,990)).resize((875,1000)),(0,k*1000)); c.paste(Image.open('ang%d.png'%a).convert('RGB').crop((20,20,820,960)).resize((851,1000)),(1050,k*1000))
c.save('v.png')
