export TEE_HELL=${TEE_HELL:-1.24} SPP=${SPP:-64} EXPO=-1.33; bash lauf.sh && python3 -I blatt.py 0,1,2,3,4,5,6,7; python3 -I - <<'E'
from PIL import Image
g=lambda i:i.point(lambda v:min(255,int((v/255)**.6*255)))
o=Image.new('RGB',(2100,2000),'white'); c=lambda f,b,k: g(Image.open(f).convert('RGB').crop(b)).resize((int((b[2]-b[0])*k),int((b[3]-b[1])*k)),3)
o.paste(c('ang2.png',(330,40,560,910),1.7),(0,0)); o.paste(c('ang1.png',(300,40,690,300),2),(400,0)); o.paste(c('ang5.png',(300,40,690,300),2),(400,530)); o.paste(c('ang0.png',(280,40,560,180),2.6),(400,1060)); o.paste(c('ang1.png',(420,740,620,910),3),(1190,0)); o.paste(c('ang3.png',(200,540,480,910),2),(1190,520)); o.paste(c('ang6.png',(330,40,560,300),2),(1190,1270)); o.paste(c('ang7.png',(130,40,480,300),1.6),(400,1440)); o.paste(c('ang0.png',(170,420,300,910),1.5),(1800,0)); o.paste(c('ang1.png',(560,440,700,560),2),(1800,740)); o.paste(c('ang4.png',(270,40,570,180),1.5),(1650,1000)); o.paste(c('ang5.png',(420,740,620,910),2.4),(1650,1270))
o.save('q.png')
E
