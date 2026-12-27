python3 nahsicht.py $1; python3 -I - $1 <<'P'
from PIL import Image
import sys; d=sys.argv[1]
g=lambda i:i.point(lambda v:min(255,int((v/255)**.6*255)))
o=Image.new('RGB',(2520,1800))
for n,i in enumerate((0,1,2,4,6)): o.paste(g(Image.open(f'{d}/browser-gross-{i}.png').convert('RGB')).resize((840,900)),((n%3)*840,(n//3)*900))
o.paste(g(Image.open(f'{d}/browser-gross-0.png').convert('RGB')).crop((560,180,1140,800)).resize((840,898)),(1680,900)); o.save('z1.png')
P
