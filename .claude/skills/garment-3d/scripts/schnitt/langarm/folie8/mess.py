# Folie 8: Außenkanten automatisch aus dem Foto (heller Grund gegen Navy), Nähte nach am Raster abgelesenen Punkten. Schreibt masse.py
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d as g1
A=lambda *q: np.array(q,float)
def lies(n):
    a=cv2.imread('roh_%s.png'%n).astype(np.float32).mean(2); return cv2.GaussianBlur(a,(0,0),.8)
def erst(z,x0,d,t=118.,hell=True):   # erste Stelle ab x0 in Richtung d, an der die Zeile hell (oder dunkel) wird
    x=int(x0)
    while 0<x+d<len(z)-1:
        a,b=z[x],z[x+d]
        if (b>=t)==hell and (a>=t)!=hell: return x+d*(t-a)/(b-a)
        x+=d
    return np.nan
gl=lambda P,s=3.: np.c_[g1(np.pad(P[:,0],12,mode='reflect',reflect_type='odd'),s)[12:-12],P[:,1]]
gly=lambda P,s=3.: np.c_[P[:,0],g1(np.pad(P[:,1],12,mode='reflect',reflect_type='odd'),s)[12:-12]]
def zz(I,ys,x0,d,um=None,anf=None,**k):   # um: erwartete Lage (Treffer weiter weg zählen nicht), anf: fester Anfangspunkt
    P=np.array([[erst(I[y],x0(y) if callable(x0) else x0,d,**k),y] for y in ys],float)
    if um is not None: P[np.abs(P[:,0]-um)>14,0]=np.nan
    if anf is not None: P[(P[:,1]<anf[1]+45)&(np.abs(P[:,0]-anf[0])>4+.75*(P[:,1]-anf[1])),0]=np.nan; P=np.vstack([[anf],P])
    m=np.isfinite(P[:,0]); print('Lücken',P[~m,1].astype(int)) if (~m).any() else 0; P[:,0]=np.interp(P[:,1],P[m,1],P[m,0]); return P
sp=lambda I,xs,y0,d: np.array([[x,erst(I[:,x],y0(x) if callable(y0) else y0,d)] for x in xs],float)
aus=lambda P,st: np.vstack([P[:-1:st],P[-1:]])
def grenze(I,ys,gx,s,w=7):   # dunkler Spalt gegen Rumpf: Halbwert zwischen Spalt und Rumpfkante. s=+1: Rumpf liegt rechts
    o=[]
    for y in ys:
        c=gx(y); z=I[y]; x=np.arange(int(c)-w,int(c)+w+1); v=z[x] if s>0 else z[x][::-1]; lo,hi=v.min(),np.median(v[-3:]); t=.5*(lo+hi); k=int(v.argmin())
        while k<len(v)-2 and v[k+1]<t: k+=1
        p=k+(t-v[k])/max(v[k+1]-v[k],1e-3); p=min(max(p,0),len(v)-1); o.append([x[0]+p if s>0 else x[-1]-p,y])
    return gl(np.array(o,float),6)
ip=lambda *q: (lambda P: lambda y: np.interp(y,P[:,0],P[:,1]))(A(*q))
F,B={},{}
I=lies('front')
YB=795; AP=330
F['armL']=A((298,330),(297.3,310),(295.7,290),(293.6,270),(291.3,250),(288.8,230),(286,210),(282.8,194),(278,182),(272,175.5),(265.5,171)); F['armR']=A((801.3,330),(802.2,310),(803.5,290),(805,270),(807,250),(809.3,230),(811.5,210),(813.6,194),(817.5,181),(824,171),(833,163),(839,158.5))
a=grenze(I,range(AP,YB),ip((330,298),(450,297),(550,295),(700,292),(795,291)),1); b=gl(zz(I,range(YB+3,915),540,-1,um=299,anf=(291,795)),1.5); F['sideL']=aus(np.vstack([a[4:-3],b])[::-1],6); F['sideL'][-1]=F['armL'][0]
a=grenze(I,range(AP,YB),ip((330,801.3),(450,800),(550,800),(700,800),(795,798)),-1); b=gl(zz(I,range(YB+3,918),560,1,um=787,anf=(798,795)),1.5); F['sideR']=aus(np.vstack([a[4:-3],b])[::-1],6); F['sideR'][-1]=F['armR'][0]
F['outL']=aus(np.vstack([F['armL'][-1:],gl(zz(I,range(192,928),lambda y:250 if y<400 else 215,-1),2.5)]),7)
m=[]
for y in range(524,858):   # Rückenteil-Ärmel stößt an: dunkle Linie dazwischen
    g=np.interp(y,[524,600,660,740,800,857],[938,942,944,943,938,930]); x=np.arange(int(g)-7,int(g)+8); v=I[y][x]; k=int(v.argmin()); m.append([x[k]-2.2,y])
F['outR']=aus(np.vstack([F['armR'][-1:],gl(np.vstack([zz(I,range(186,516),lambda y: 838 if y<260 else 860,1),np.array(m)[4:-14],[[928.5,849],[925,855]],zz(I,range(864,929),865,1)]),3.)]),7)
F['inL']=aus(np.vstack([F['sideL'][::-1][:aus(a[4:-3],6).shape[0]-2],gl(zz(I,range(YB+3,928),215,1,um=None,anf=(291,795)),1.5)]),1)[::1]
F['inR']=np.vstack([F['sideR'][::-1][:aus(a[4:-3],6).shape[0]-2],gl(zz(I,range(YB+3,925),860,-1,anf=(798,795)),1.5)])
for k in ('inL','inR'): P=F[k]; F[k]=np.vstack([P[P[:,1]<YB-4],aus(P[P[:,1]>=YB],5)])
F['cufL']=np.vstack([F['outL'][-1:],A((176,931.3),(190,931.8),(212,932),(235,932),(248,931)),F['inL'][-1:]]); F['cufR']=np.vstack([F['outR'][-1:],A((900,932),(880,932.3),(860,931.8),(842,930.5),(830,928.5)),F['inR'][-1:]])
F['outL'][-1]=(169.5,930); F['cufL'][0]=(169.5,930); F['outR'][-1]=(907,931); F['cufR'][0]=(907,931)
F['hem']=np.vstack([F['sideL'][:1],A((318,916.3),(345,917.3),(400,917.6),(470,917.6),(545,917.6),(620,917.6),(690,917.6),(740,917.6),(766,917.5)),F['sideR'][:1]])
_x=.5*(F['sideL'][0,0]+F['sideR'][0,0]); _w=.5*(F['sideR'][0,0]-F['sideL'][0,0]); t=-np.cos(np.linspace(0,np.pi,41)); F['hemP']=np.c_[_x+_w*t,np.interp(t,[-1,1],[F['sideL'][0,1],F['sideR'][0,1]])+6*np.maximum(1-t**2,0)]
F['neck']=A((435.5,77.5),(437.3,87),(440.3,98),(445.5,111),(452.5,124.5),(461,137),(470.5,148.5),(481,159),(491,167.3),(502,174),(515,179.5),(530,184),(545,186),(557,186.3),(572,185.3),(588,181.5),(600,176.5),(610.5,170.7),(621,164),(632,154.5),(643,142.5),(652.5,129.5),(660,116.5),(666,103),(670.3,90),(672.5,79.5))
F['topf']=A((464.3,65),(464.5,77),(466.3,89),(470,102),(476.5,115),(486.5,129.5),(498,141),(510.5,149.7),(525,155.7),(540,158.8),(556,159.6),(572,158.2),(587,154.6),(602,147.6),(615,138),(627,126),(636.3,113.5),(643,101),(647.2,89),(648.8,77),(648.8,66.5))
for i in (0,-1): F['neck'][i,1]=np.mean([erst(I[:,int(F['neck'][i,0])+j],130,-1) for j in (-3,-2,-1,0,1,2,3)])
F['NL'],F['NR']=F['neck'][0],F['neck'][-1]
F['shL']=np.vstack([F['armL'][-1:],aus(gly(sp(I,range(274,428),250,-1),4.),12),F['neck'][:1]]); F['shR']=np.vstack([F['neck'][-1:],aus(gly(sp(I,range(680,833),lambda x:200 if x<800 else 170,-1),4.),12),F['armR'][-1:]])
I=lies('back')
B['armL']=A((307,330),(306.4,310),(305.3,290),(303.6,270),(301.8,250),(300.2,230),(299,212),(296.8,197),(292.5,185.5),(286,175.5),(277,166.5)); B['armR']=A((785.6,330),(786,310),(787,290),(788.6,270),(790,250),(791.2,230),(793.5,212),(798,199),(804,188),(811.5,176),(821.5,163.5))
YB=788
a=grenze(I,range(AP,YB),ip((330,307),(450,304),(550,301),(700,299),(788,299)),1); b=gl(zz(I,range(YB+4,909),540,-1,um=307,anf=(299,788)),1.5); B['sideL']=aus(np.vstack([a[4:-3],b])[::-1],6); B['sideL'][-1]=B['armL'][0]
a=grenze(I,range(AP,YB),ip((330,785.6),(450,789),(550,791),(700,791),(788,790)),-1); b=gl(zz(I,range(YB+4,909),550,1,um=779,anf=(790,788)),1.5); B['sideR']=aus(np.vstack([a[4:-3],b])[::-1],6); B['sideR'][-1]=B['armR'][0]
B['outR']=aus(np.vstack([B['armR'][-1:],gl(zz(I,range(190,926),lambda y:823 if y<230 else 860,1),2.5)]),7); B['outR'][-1]=(899.8,926.5)
ce=.5*(B['armL'][-1,0]+B['armR'][-1,0]); sp_=.5*(B['sideL'][:,0].mean()+B['sideR'][:,0].mean()); q=B['outR'].copy(); q[:,0]=2*sp_-q[:,0]
P=gl(zz(I,range(190,502),lambda y:281 if y<215 else 262 if y<260 else 250,-1),2.5); C=gl(zz(I,range(868,926),230,-1),2.)
y=q[:,1]; dP=lambda t: np.interp(t,P[:,1],P[:,0])-np.interp(t,q[:,1],q[:,0]); dC=lambda t: np.interp(t,C[:,1],C[:,0])-np.interp(t,q[:,1],q[:,0]); d1,d2=dP(np.arange(470,500.)).mean(),dC(np.arange(870,890.)).mean(); print('Versatz verdeckter Ärmel',d1.round(1),d2.round(1))
t=np.clip((y-500)/370,0,1); t=t*t*(3-2*t); off=np.where(y<470,dP(y),np.where(y>890,dC(y),d1+(d2-d1)*t)); q[:,0]+=off; q[0]=B['armL'][-1]; B['outL']=q; B['outL'][-1]=(187.5,926)
for s,x0,d,kk in (('L',230,1,'sideL'),('R',860,-1,'sideR')):
    P=B[kk][::-1]; B['in'+s]=np.vstack([P[P[:,1]<YB-4],aus(gl(zz(I,range(YB+4,924),x0,d,anf=((299,788) if s=='L' else (790,788))),1.5),5)])
B['cufL']=np.vstack([B['outL'][-1:],A((195,926.8),(215,927),(240,926.5),(258,925)),B['inL'][-1:]]); B['cufR']=np.vstack([B['outR'][-1:],A((880,928),(860,928),(840,927.3),(825,925.8)),B['inR'][-1:]])
B['hem']=np.vstack([B['sideL'][:1],A((325,910.5),(345,911),(400,911.3),(470,911.3),(545,911.3),(620,911.5),(690,911.8),(740,911.8),(762,911.5)),B['sideR'][:1]])
B['neck']=A((431.5,79.5),(441,83),(455,87.5),(470,91.2),(490,95),(510,97.4),(530,98.5),(548,98.5),(570,97),(590,94),(608,90.5),(625,86.2),(640,81.5),(653,77)); [B['neck'].__setitem__((i,1),np.mean([erst(I[:,int(B['neck'][i,0])+j],130,-1) for j in (-3,-2,-1,0,1,2,3)])) for i in (0,-1)]; B['neckP']=B['neck'].copy(); B['NL'],B['NR']=B['neck'][0],B['neck'][-1]
B['topb']=A((447,67.3),(452,66),(460,67),(470,70),(480,73),(492,75.8),(505,78),(515,79.1),(530,79.5),(545,79.5),(562,79),(577,77.5),(590,75.7),(602,73),(612,70.7),(622,67.3),(631,64.8),(637,64),(642,65.8))
B['shL']=np.vstack([B['armL'][-1:],aus(gly(sp(I,range(286,424),250,-1),4.),12),B['neck'][:1]]); B['shR']=np.vstack([B['neck'][-1:],aus(gly(sp(I,range(662,815),lambda x:200 if x<780 else 172,-1),4.),12),B['armR'][-1:]])
o='# erzeugt von mess.py: Kanten in Pixeln der Arbeitsfläche (lage.py), Vorderbild F, Rückenbild B (Bild links = image-links)\nA=lambda *q: np.array(q,float)\n'
for n,Q in (('F',F),('B',B)):
    for k,v in Q.items(): assert np.isfinite(v).all(),(n,k,v[~np.isfinite(v).all(-1)] if v.ndim>1 else v); o+="%s['%s']=%s\n"%(n,k,'A('+','.join('(%g,%g)'%tuple(np.round(p,2)) for p in v)+')' if v.ndim>1 else 'A(%g,%g)'%tuple(v))
o+="for Q in (F,B): Q['SL'],Q['SR'],Q['AL'],Q['AR']=Q['armL'][-1],Q['armR'][-1],Q['armL'][0],Q['armR'][0]\n"
open('masse.py','w').write(o); print(len(o),{k:len(v) for k,v in F.items()})
