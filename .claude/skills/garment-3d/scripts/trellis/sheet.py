import sys
from PIL import Image, ImageDraw, ImageFont
D,name=sys.argv[1].rstrip('/')+'/',sys.argv[2]; out=sys.argv[3].rstrip('/')+'/' if len(sys.argv)>3 else 'teamshop-3d/docs/modelle/trellis/'
KD=sys.argv[4].rstrip('/')+'/' if len(sys.argv)>4 else D
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11)
except Exception: F=ImageFont.load_default()
H=680
def fit(p,h=H):
    im=Image.open(p).convert('RGB'); return im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
pan=[('Katalog vorne',fit(KD+'front.png')),('3D-Modell vorne',fit(D+'ang0.png')),('Katalog hinten',fit(KD+'back.png')),('3D-Modell hinten',fit(D+'ang4.png'))]
W=sum(p.width for _,p in pan)+10*(len(pan)+1); S=Image.new('RGB',(W,750),'white'); d=ImageDraw.Draw(S); x=10
for t,p in pan: d.text((x+10,12),t,fill='black',font=F); S.paste(p,(x,39)); x+=p.width+10
S.save(out+name+'-vergleich.jpg',quality=90)
G=Image.new('RGB',(2400,1400),'white')
for i in range(8): G.paste(Image.open(D+f'ang{i}.png').convert('RGB').resize((600,700),Image.LANCZOS),((i%4)*600,(i//4)*700))
G.save(out+name+'-8-winkel.jpg',quality=90); print('ok',S.size)
