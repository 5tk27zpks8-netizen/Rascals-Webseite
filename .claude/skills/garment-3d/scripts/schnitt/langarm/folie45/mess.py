# Folie 45: Außenkanten automatisch aus dem Foto (heller Grund gegen Navy), Nähte nach am Raster abgelesenen Punkten. Schreibt masse.py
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
c=1088.; F,B={},{}
I=lies('front'); AP=345; YB=833
F['armL']=A((339,345),(337.8,325),(335.3,300),(331.5,275),(327,250),(322.5,234),(316,220),(309,208.5),(300,196),(291,183),(284.5,171.5),(281,161))
F['armR']=A((756,345),(757,325),(760,303),(765,282),(771.5,262),(779,245),(788.5,229),(798.5,212),(807,196),(814.5,181),(820.5,169),(824.5,160.5))
r=ip((345,339),(380,340.6),(410,341.8),(433,343.5),(438,345)); a=np.array([[r(y),y] for y in range(AP,440)]); b=gl(zz(I,range(442,908),420,-1,um=342),2.5); F['sideL']=aus(gl(np.vstack([a,b]),3)[::-1],6); F['sideL']=np.vstack([[340.5,913],F['sideL'][F['sideL'][:,1]<906]]); F['sideL'][-1]=F['armL'][0]
r=ip((345,756),(380,754),(410,751),(440,746),(462,741),(468,739.5)); a=np.array([[r(y),y] for y in range(AP,466)]); b=gl(zz(I,range(470,904),690,1,um=736),2.5); F['sideR']=aus(gl(np.vstack([a,b]),3)[::-1],6); F['sideR']=np.vstack([[736,913],F['sideR'][F['sideR'][:,1]<902]]); F['sideR'][-1]=F['armR'][0]
F['outL']=aus(np.vstack([F['armL'][-1:],gl(zz(I,range(168,925),lambda y: 290 if y<200 else 268 if y<330 else 235,-1),2.5)]),7); F['outL']=np.vstack([F['outL'][F['outL'][:,1]<922],[195.5,930]])
F['outR']=aus(np.vstack([F['armR'][-1:],gl(zz(I,range(167,922),lambda y: 815 if y<200 else 835 if y<330 else 860,1),2.5)]),7); F['outR']=np.vstack([F['outR'][F['outR'][:,1]<918],[894.5,926.5]])
r=ip((345,339),(380,340),(410,340.5),(433,340.5)); a=np.array([[r(y),y] for y in range(AP,434)]); b=gl(zz(I,range(438,922),lambda y: 318 if y<500 else 300 if y<650 else 262,1),2.5); F['inL']=aus(gl(np.vstack([a,b]),2),5); F['inL'][0]=F['armL'][0]; F['inL']=np.vstack([F['inL'][F['inL'][:,1]<918],[288,928]])
r=ip((345,756),(380,755),(410,753),(440,751),(460,750.5)); a=np.array([[r(y),y] for y in range(AP,460)]); b=gl(zz(I,range(466,920),lambda y: 775 if y<520 else 795 if y<700 else 825,-1),2.5); F['inR']=aus(gl(np.vstack([a,b]),2),5); F['inR'][0]=F['armR'][0]; F['inR']=np.vstack([F['inR'][F['inR'][:,1]<916],[802.5,926]])
F['cufL']=np.vstack([F['outL'][-1:],A((205,932.5),(222,934.3),(240,934.8),(258,933.5),(274,931)),F['inL'][-1:]]); F['cufR']=np.vstack([F['outR'][-1:],A((880,929.5),(862,931.3),(845,932),(828,931),(813,928.8)),F['inR'][-1:]])
F['hem']=np.vstack([F['sideL'][:1],A((352,916.6),(370,917.3),(400,917.6),(470,917.8),(545,918),(620,917.8),(690,917.2),(710,916.8),(724,915.8)),F['sideR'][:1]])
t=np.linspace(0,1,41); F['hemP']=np.c_[F['hem'][0,0]+(F['hem'][-1,0]-F['hem'][0,0])*t,913.5-7.0*4*t*(1-t)]; F['hemP'][[0,-1]]=F['hem'][[0,-1]]
F['neck']=A((438,77.5),(440.5,86),(445.5,97),(452,107.5),(460,117),(470,125.5),(482,132),(495,136.8),(510,140),(530,142.2),(550,142.8),(575,142.3),(597,140.2),(615,136.8),(630,131.8),(643,125),(654,115),(662,104),(668,92.5),(671.5,79.5))
F['topf']=A((461,68),(461.6,75),(465,83),(471,91.5),(478,100),(488,108),(500,113.3),(518,117),(540,118.8),(560,119.2),(580,118.6),(600,117),(615,113.8),(628,108),(639,99),(647,88.5),(652.5,78),(655.3,69))
TOP=A((461,67),(466.5,64),(480,67.7),(500,72.6),(520,75.2),(545,76.3),(565,76.3),(590,75.3),(610,73.2),(628,70.4),(640,68),(649.5,62.8),(655,68))
for i in (0,-1): F['neck'][i,1]=np.mean([erst(I[:,int(F['neck'][i,0])+j],115,-1) for j in (-3,-2,-1,0,1,2,3)])
F['NL'],F['NR']=F['neck'][0],F['neck'][-1]; F['oben']=TOP
F['shL']=np.vstack([F['armL'][-1:],aus(gly(sp(I,range(290,430),200,-1),4.),12),F['neck'][:1]]); F['shR']=np.vstack([F['neck'][-1:],aus(gly(sp(I,range(680,818),190,-1),4.),12),F['armR'][-1:]])
# Rückansicht gibt es nicht: gleicher Schnitt gespiegelt, Halsausschnitt hinten hoch (Unterkante des hinteren Bündchens ist im Ausschnitt des Fotos sichtbar)
sp_=lambda P: np.atleast_2d(P)*[-1,1]+[c,0]
for k,g in (('armL','armR'),('armR','armL'),('sideL','sideR'),('sideR','sideL'),('outL','outR'),('outR','outL'),('inL','inR'),('inR','inL')): B[k]=sp_(F[g])
for k,g in (('cufL','cufR'),('cufR','cufL')): B[k]=sp_(F[g])
B['hem']=sp_(F['hem'])[::-1]; hn=np.vstack([F['neck'][:1],A((447,84.5),(460,89),(480,93),(500,95.8),(520,97.4),(555,98.2),(590,97.2),(610,95.2),(630,92),(648,87.5),(661,83.5)),F['neck'][-1:]]); B['neck']=sp_(hn)[::-1]; B['neckP']=B['neck'].copy(); B['topb']=sp_(TOP)[::-1]; B['NL'],B['NR']=B['neck'][0],B['neck'][-1]; B['shL']=sp_(F['shR'])[::-1]; B['shR']=sp_(F['shL'])[::-1]
o='# erzeugt von mess.py: Kanten in Pixeln der Arbeitsfläche (lage.py), Vorderbild F, Rückseite B gespiegelt\nA=lambda *q: np.array(q,float)\n'
for n,Q in (('F',F),('B',B)):
    for k,v in Q.items(): assert np.isfinite(v).all(),(n,k,v[~np.isfinite(v).all(-1)] if v.ndim>1 else v); o+="%s['%s']=%s\n"%(n,k,'A('+','.join('(%g,%g)'%tuple(np.round(p,2)) for p in v)+')' if v.ndim>1 else 'A(%g,%g)'%tuple(v))
o+="for Q in (F,B): Q['SL'],Q['SR'],Q['AL'],Q['AR']=Q['armL'][-1],Q['armR'][-1],Q['armL'][0],Q['armR'][0]\n"
open('masse.py','w').write(o); print(len(o),{k:len(v) for k,v in F.items()})
