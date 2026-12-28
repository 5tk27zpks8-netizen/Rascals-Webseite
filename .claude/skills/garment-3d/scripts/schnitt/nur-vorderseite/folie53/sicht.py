from PIL import Image
import sys
h=float(sys.argv[1]) if len(sys.argv)>1 else .55
g=lambda i:i.point(lambda v:min(255,int((v/255)**h*255)))
o=Image.new('RGB',(2400,2000),'white'); c=lambda f,b,k: g(Image.open(f).convert('RGB').crop(b)).resize((int((b[2]-b[0])*k),int((b[3]-b[1])*k)),3)
o.paste(c('v.png',(0,0,2000,1000),1.05),(0,0)); o.paste(c('ang4.png',(0,40,840,920),1.0),(0,1070)); o.paste(c('ang2.png',(280,40,600,920),1.0),(850,1070)); o.paste(c('ang3.png',(80,40,760,920),1.0),(1180,1070)); o.paste(c('ang0.png',(270,60,570,200),1.8),(1860,1070)); o.paste(c('ang4.png',(270,60,570,200),1.8),(1860,1330)); o.paste(c('ang1.png',(420,60,720,360),1.3),(1860,1590)); o.save('q.png')
