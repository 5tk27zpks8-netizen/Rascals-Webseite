# Folie 44 (Hoodie): Außenkanten automatisch aus dem Foto (heller Grund gegen Navy), Nähte nach am Raster abgelesenen Punkten. Schreibt masse.py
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
I=lies('front'); T_=np.linspace
ks=lambda P,s=2.: gl(np.array([[np.interp(y,P[:,1],P[:,0]),y] for y in np.arange(P[0,1],P[-1,1]+1)],float),s)   # Stützpunkte -> glatte Kante je Zeile
# Rumpfkante (Berührungslinie mit dem Ärmel) am Raster abgelesen, von oben nach unten
SL_=A((339.5,345),(339.5,460),(340,500),(339,540),(337.5,600),(336,640),(334,680),(333.2,705),(332.4,740),(331.6,780),(331.2,805),(330.9,822),(332.2,830),(333.6,842),(334.4,860),(335.6,868),(336,874))
SR_=A((764.3,345),(763.6,380),(763,440),(763,520),(762.5,560),(762.2,620),(762.5,700),(762.5,760),(762,790),(761,803),(758.6,818),(755,830),(752,838),(749.5,848),(748.2,858),(748.8,868),(749,874))
F['armL']=A((339.5,345),(339,325),(337.6,305),(335.6,285),(333,265),(329.5,248),(325,234),(318,221),(309,211),(299,203.6),(290,199),(282.4,196.5))
F['armR']=A((764.3,345),(764,325),(763.8,300),(764.2,275),(766,259),(771,248),(779,238),(787.5,228.5),(794,219),(798.5,210.5),(802.2,202))
F['sideL']=aus(ks(SL_,3)[::-1],6); F['sideL']=np.vstack([[337.5,882.5],F['sideL']]); F['sideL'][-1]=F['armL'][0]
F['sideR']=aus(ks(SR_,3)[::-1],6); F['sideR']=np.vstack([[744.5,883],F['sideR']]); F['sideR'][-1]=F['armR'][0]
F['armL'][-1,0]=erst(I[196],300,-1); F['armR'][-1,0]=erst(I[202],780,1); F['armL'][-1,1]=196; F['armR'][-1,1]=202
F['outL']=aus(np.vstack([F['armL'][-1:],gl(zz(I,range(200,950),lambda y: 290 if y<232 else 275 if y<430 else 235,-1),2.0)]),7); F['outL']=np.vstack([F['outL'][F['outL'][:,1]<948],[213.8,957.5]])
F['outR']=aus(np.vstack([F['armR'][-1:],gl(zz(I,range(206,956),lambda y: 795 if y<232 else 812 if y<370 else 840,1),2.0)]),7); F['outR']=np.vstack([F['outR'][F['outR'][:,1]<954],[872.6,963.2]])
a=ks(np.vstack([SL_[SL_[:,1]<810],A((330.7,824),(331,840),(331.6,858))]),3); b=zz(I,range(866,953),lambda y: 290,1); F['inL']=aus(np.vstack([a,gl(b,1.6)]),6); F['inL']=np.vstack([F['inL'][F['inL'][:,1]<950],[303,959.5]]); F['inL'][0]=F['armL'][0]
a=ks(np.vstack([SR_[SR_[:,1]<804],A((759.4,818),(756.6,830),(754.4,838),(752.8,846))]),3); b=zz(I,range(854,958),lambda y: 800,-1); F['inR']=aus(np.vstack([a,gl(b,1.6)]),6); F['inR']=np.vstack([F['inR'][F['inR'][:,1]<956],[787.4,965.2]]); F['inR'][0]=F['armR'][0]
F['cufL']=np.vstack([F['outL'][-1:],A((230,958),(250,959),(270,960),(288,960.4)),F['inL'][-1:]]); F['cufR']=np.vstack([F['outR'][-1:],A((855,963.6),(835,964.2),(815,965),(800,965.6)),F['inR'][-1:]])
F['hem']=np.vstack([F['sideL'][:1],A((350,884.6),(372,885.6),(400,884.4),(430,882.4),(470,882),(520,882.6),(580,884.4),(640,886.2),(690,887.6),(718,888.2),(734,887)),F['sideR'][:1]])
t=np.linspace(0,1,41); F['hemP']=np.c_[F['hem'][0,0]+(F['hem'][-1,0]-F['hem'][0,0])*t,882.5-14.0*(1-np.abs(2*t-1)**3.5)]; F['hemP'][[0,-1]]=F['hem'][[0,-1]]
# Halsausschnitt liegt unter der Kapuze (im Foto verdeckt): so gelegt, dass die Kapuze ihn von allen Seiten verdeckt
F['neck']=A((455,97),(461,112),(474,127),(495,138.5),(520,145.5),(547,148),(574,145.8),(599,139),(620,128),(633.5,113),(640,97)); F['topf']=F['neck']*[.9,1]+[54.7,-20]
TOP=A((465,78),(547,84),(630,78))
F['NL'],F['NR']=F['neck'][0],F['neck'][-1]; F['oben']=TOP
F['shL']=np.vstack([F['armL'][-1:],aus(gly(sp(I,range(292,364),215,-1),3.),12),A((380,125.5),(405,116),(430,106)),F['neck'][:1]]); F['shR']=np.vstack([F['neck'][-1:],A((665,109),(690,120.5),(715,132.3)),aus(gly(sp(I,range(732,794),220,-1),3.),12),F['armR'][-1:]])
# Kapuze (Pixel): B Unterkante auf dem Stoff, A Öffnungskante, vorn von links (Körper rechts) nach rechts; NAHT Ärmelansatz; TASCHE Umriss
H=dict(
 Bl=A((366,132),(371,130.4),(380,129.8),(400,130.6),(430,133.4),(460,137.8),(470,140.6),(482,145.8),(496,150.8),(514,154.4),(533,156.4)),
 FAL=[A((468,139.6),(485,141.6),(503,144.6),(520,149.2),(533,153.6)),A((553,153.4),(562,151),(576,148.2),(596,145),(615,142),(640,138.8))],
 Al=A((375.5,57.5),(394,68.6),(415,78),(440,89),(455,96),(470,103),(485,111),(500,119.5),(520,130.5),(535,138.5),(545,143.6)),
 Br=A((729,139),(716,136.4),(700,136.8),(675,138.6),(648,138.6),(633,144),(615,152),(600,157),(585,160),(568,161),(553,160),(537,156.6)),
 Ar=A((717.5,64.5),(700,78.6),(682,89.5),(665,98),(640,107),(620,113.5),(600,119.5),(590,125),(575,130),(558,137),(548,143.8),(537,156.6)),
 AUl=A((375.5,57.5),(373.6,68),(373.5,90),(372,98),(374.6,107),(371.8,115),(366.5,122),(366,132)),
 AUr=A((717.5,64.5),(720,78),(719.8,96),(719.6,108),(722.4,118),(729,130),(729,139)),
 Nl=A((262.5,253),(275,257),(300,270.5),(320,281.5),(330,287.5),(336.6,292)),Nr=A((824,260.5),(810,266),(790,276),(775,287),(766,296)),
 T=A((401,580.5),(440,578.5),(500,578),(560,578.6),(620,580.6),(660,582.4),(679.5,584),(686,618),(694,655),(702,693),(711,728),(719,756),(724.5,776),(719,800),(712,829),(358.5,827),(350,800),(343,774),(352,751),(366,722),(379,686),(389,645),(397,607)))
H['T']=np.c_[541+(H['T'][:,0]-541)*.957,824-(829-H['T'][:,1])*1.024]   # Bauch steht näher an der Kamera: Tasche so gelegt, dass sie im Bild auf dem Foto liegt
# Rückansicht gibt es nicht: gleicher Schnitt gespiegelt
sp_=lambda P: np.atleast_2d(P)*[-1,1]+[c,0]
for k,g in (('armL','armR'),('armR','armL'),('sideL','sideR'),('sideR','sideL'),('outL','outR'),('outR','outL'),('inL','inR'),('inR','inL')): B[k]=sp_(F[g])
for k,g in (('cufL','cufR'),('cufR','cufL')): B[k]=sp_(F[g])
B['hem']=sp_(F['hem'])[::-1]; hn=A((455,97),(468,101),(490,104.2),(520,106),(547,106.4),(574,106),(604,104.2),(627,101),(640,97)); B['neck']=sp_(hn)[::-1]; B['neckP']=B['neck'].copy(); B['topb']=sp_(hn*[.9,1]+[54.7,-18])[::-1]; B['NL'],B['NR']=B['neck'][0],B['neck'][-1]; B['shL']=sp_(F['shR'])[::-1]; B['shR']=sp_(F['shL'])[::-1]
o='# erzeugt von mess.py: Kanten in Pixeln der Arbeitsfläche (lage.py), Vorderbild F, Rückseite B gespiegelt\nA=lambda *q: np.array(q,float)\n'
for n,Q in (('F',F),('B',B)):
    for k,v in Q.items(): assert np.isfinite(v).all(),(n,k,v[~np.isfinite(v).all(-1)] if v.ndim>1 else v); o+="%s['%s']=%s\n"%(n,k,'A('+','.join('(%g,%g)'%tuple(np.round(p,2)) for p in v)+')' if v.ndim>1 else 'A(%g,%g)'%tuple(v))
o+="for Q in (F,B): Q['SL'],Q['SR'],Q['AL'],Q['AR']=Q['armL'][-1],Q['armR'][-1],Q['armL'][0],Q['armR'][0]\n"
o+='H={}\n'+''.join("H['%s']=%s\n"%(k,'A('+','.join('(%g,%g)'%tuple(p) for p in v)+')') for k,v in H.items() if k!='FAL')+'H[\'FAL\']=['+','.join('A('+','.join('(%g,%g)'%tuple(p) for p in v)+')' for v in H['FAL'])+']\n'
open('masse.py','w').write(o); print(len(o),{k:len(v) for k,v in F.items()})
