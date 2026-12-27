# Welligkeit der Ärmelkontur (45-87 % Höhe): Foto gegen Modell, in Pixeln bei gleicher Breite
import sys,numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter1d as g
def k(p,b=None,hell=None):
    a=np.array(Image.open(p).convert('RGB')).astype(float).min(2)
    if b: a=a[b[1]:b[3],b[0]:b[2]]
    m=a<110; y=np.where(m.sum(1)>4)[0]; m=m[y[0]:y[-1]+1]; H=len(m); r=range(int(.45*H),int(.87*H)); x=np.array([np.where(m[i])[0][[0,-1]] for i in r],float); W=np.ptp(np.where(m.any(0))[0]); f=1130/W; n=len(x); s=n*.09
    return [((lambda d:(round(float(d.std()),2),round(float(abs(d).max()),1)))((x[:,j]-g(x[:,j],s))[int(s):-int(s)]*f)) for j in (0,1)]
D=sys.argv[1]
for n,q,i in (('vorn','front.png',0),('hinten','back.png',4)): print(n,'Foto',k(q),'Modell',k(D+'/browser-gross-%d.png'%i,(100,200,1580,1500)))
