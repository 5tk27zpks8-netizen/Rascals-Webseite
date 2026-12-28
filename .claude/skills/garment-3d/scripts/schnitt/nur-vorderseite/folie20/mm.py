import sys,numpy as np; from PIL import Image
g=lambda i,b: i.crop(b).resize((1200,1200),3).point(lambda v:min(255,int((v/255)**.6*255)))
q=Image.open(sys.argv[1]+'/browser-gross-0.png').convert('RGB'); a=np.array(q).astype(int)[170:1500]; m=(a.max(2)<90); x=np.where(m[400:900].sum(0)>200)[0]; y=np.where(m.sum(1)>30)[0]+170
f=Image.open('rahmen.png').convert('RGB'); s=(y[-1]-y[0])/(1196-41.); cx=(x[0]+x[-1])/2; b=(340,120,840,470) if 0 else (350,30,780,460); t=lambda X,Y: (int((X-560)*s+cx),int((Y-41)*s+y[0]))
if len(sys.argv)>2: b=tuple(int(v) for v in sys.argv[2].split(','))
o=Image.new('RGB',(2400,1200)); o.paste(g(q,t(*b[:2])+t(*b[2:])),(0,0)); o.paste(g(f,b),(1200,0)); o.save('m.png'); print(s,cx)
