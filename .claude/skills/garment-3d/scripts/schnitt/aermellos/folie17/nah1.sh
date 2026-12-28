python3 -I - <<'P'
from PIL import Image
c=lambda n,b_,k: Image.open(n).convert('RGB').crop(b_).resize((int((b_[2]-b_[0])*k),int((b_[3]-b_[1])*k)),3)
o=Image.new('RGB',(2100,1400)); o.paste(c('ang1.png',(330,60,560,300),3),(0,0)); o.paste(c('ang2.png',(280,120,560,520),1.9),(700,0)); o.paste(c('ang5.png',(420,140,640,520),1.9),(1250,0)); o.paste(c('ang0.png',(180,120,330,500),1.9),(1700,0)); o.paste(c('front.png',(210,60,560,220),2),(0,780)); o.paste(c('front.png',(210,170,330,500),1.9),(720,770)); o.paste(c('ang2.png',(280,700,560,900),2.6),(1000,790)); o.paste(c('ang0.png',(170,760,420,900),1.8),(1740,790)); o.paste(c('ang0.png',(260,50,580,190),2.1),(0,1105))
g=lambda i:i.point(lambda v:min(255,int((v/255)**.65*255))); g(o).save('q.png')
P
