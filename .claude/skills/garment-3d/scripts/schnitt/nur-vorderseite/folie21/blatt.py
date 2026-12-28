from PIL import Image
import sys
A=[int(x) for x in (sys.argv[1] if len(sys.argv)>1 else '0,1,2,7,4,5').split(',')]
o=Image.new('RGB',(840*3,980*((len(A)+2)//3)),'white')
for n,a in enumerate(A): o.paste(Image.open('ang%d.png'%a).convert('RGB'),((n%3)*840,(n//3)*980))
o.save('z.png')
c=Image.new('RGB',(2000,1000),'white'); c.paste(Image.open('katalog-vorn.png').convert('RGB').crop((90,30,990,960)).resize((968,1000),3),(0,0)); a=Image.open('ang0.png').convert('RGB'); c.paste(a.crop((20,20,820,960)).resize((851,1000),3),(1060,0)); c.save('v.png')
