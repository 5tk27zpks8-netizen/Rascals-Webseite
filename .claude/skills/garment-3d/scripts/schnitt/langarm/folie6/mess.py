# Folie 6 (Hoodie, Vorder- und Rückenfoto): Außenkanten automatisch aus dem Foto (heller Grund gegen Navy), Nähte nach am Raster abgelesenen Punkten. Schreibt masse.py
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
def seite(Q,I,armL,armR,gL,gR,yL,yR,hemL,hemR,uL,uR,hem,cL,cR,x0L,x0R):   # eine Ansicht: Rumpfkanten am dunklen Spalt, darunter gegen den hellen Grund, Ärmelumriss, Bündchen
    Q['armL'],Q['armR']=A(*armL),A(*armR); AP=int(Q['armL'][0,1])
    for s,g,y,h,d in (('L',gL,yL,hemL,-1),('R',gR,yR,hemR,1)):
        a=grenze(I,range(AP,y),ip(*g),-d); g0=ip(*g)(y); b=gl(zz(I,range(y+3,int(h[1])-3),544,d,anf=(g0,y)),1.5)
        P=np.vstack([a[4:-3],b])[::-1]; n=len(b); Q['side'+s]=np.vstack([[h],aus(P[(P[:,1]<h[1]-4)],6)]); Q['side'+s][-1]=Q['arm'+s][0]
        u=(uL if d<0 else uR); xo=x0L if d<0 else x0R; Q['out'+s]=aus(np.vstack([Q['arm'+s][-1:],gl(zz(I,range(int(Q['arm'+s][-1,1])+5,int(u[0][1])-6),xo,d),2.2),[u[0]]]),7)
        c=gl(zz(I,range(y+4,int(u[1][1])-5),(lambda y_: 228 if d<0 else 855),-d,um=None,anf=(g0,y)),1.6); top=a[4:-3]; Q['in'+s]=np.vstack([[Q['arm'+s][0]],aus(top[top[:,1]<y-6],6)[1:],aus(c,5),[u[1]]])
    Q['hem']=np.vstack([[hemL],A(*hem),[hemR]]); Q['cufL']=np.vstack([Q['outL'][-1:],A(*cL),Q['inL'][-1:]]); Q['cufR']=np.vstack([Q['outR'][-1:],A(*cR),Q['inR'][-1:]])
I=lies('front')
seite(F,I,((303,395),(301.5,375),(299.5,355),(297,335),(294.5,316),(291.5,300),(287,286),(281,272),(274,260),(269,249),(265.5,241),(262.5,235)),((796.5,395),(799,375),(801.5,355),(804,335),(806.5,318),(810,302),(814.5,288),(819.5,275),(826,263),(832.5,251),(838,242),(842,237)),
 ((395,302.5),(450,304.5),(520,305),(560,304),(600,303),(650,301.5),(700,300),(750,299.5),(800,299)),((395,796.7),(450,791),(500,789.5),(600,788.5),(700,788.5),(750,787),(785,785.5)),798,784,(318.6,933.5),(766.8,932),((186,944),(268,940.5)),((880,945.5),(805,937.5)),
 ((326,939),(340,942),(365,943.8),(400,944.8),(450,945),(545,945),(640,945),(690,944.8),(720,943.6),(745,941.5),(758,938.5)),((205,945.6),(225,946),(245,945),(260,943)),((862,946.6),(845,946),(825,944.4),(812,941.4)),
 lambda y: 262 if y<262 else 250 if y<330 else 225,lambda y: 836 if y<262 else 848 if y<330 else 870)
I2=lies('back')
seite(B,I2,((296.5,395),(294.5,375),(292.5,352),(290.5,333),(288.5,316),(286,300),(282.5,286),(277.5,273),(271,261),(265,250),(260,239),(256.5,230)),((781.5,395),(783,375),(784.5,352),(786.5,333),(788.5,316),(791.5,300),(795.5,285),(800.5,272),(806,259),(813,248),(820.5,237),(826,229)),
 ((395,296),(450,298),(500,298.5),(550,297),(650,296),(700,296),(750,296.5),(775,296.5)),((395,781.2),(450,779),(500,777.8),(600,777.5),(700,778.5),(770,778)),778,772,(312.6,930),(762.6,932),((202.5,941),(277,935)),((879,944),(802,938)),
 ((320,935),(335,939),(355,942),(380,943.5),(420,944),(540,944),(650,944),(700,943),(725,941.5),(745,938)),((210,943.8),(228,944.3),(245,943.3),(262,940)),((862,946.6),(845,946.4),(825,944.4),(812,941.8)),
 lambda y: 262 if y<262 else 250 if y<330 else 230,lambda y: 816 if y<262 else 835 if y<330 else 865)
t=np.linspace(0,1,41); h=F['hem']; F['hemP']=np.c_[h[0,0]+(h[-1,0]-h[0,0])*t,(h[0,1]+(h[-1,1]-h[0,1])*t)-5.*(1-np.abs(2*t-1)**3.5)]; F['hemP'][[0,-1]]=h[[0,-1]]
# Halsausschnitt liegt unter der Kapuze (im Foto verdeckt)
ny=lambda y: 142+(np.asarray(y,float)-97)*91/51.
F['neck']=A((455,97),(461,112),(474,127),(495,138.5),(520,145.5),(547,148),(574,145.8),(599,139),(620,128),(633.5,113),(640,97)); F['neck'][:,1]=ny(F['neck'][:,1]); F['topf']=F['neck']*[.9,1]+[54.7,-20]
F['oben']=A((465,123),(547,129),(630,123)); F['NL'],F['NR']=F['neck'][0],F['neck'][-1]
F['shL']=np.vstack([F['armL'][-1:],aus(gly(sp(I,range(272,352),262,-1),3.),10),A((375,171.5),(400,162),(428,151.5)),F['neck'][:1]]); F['shR']=np.vstack([F['neck'][-1:],A((665,152),(692,162),(718,171.5)),aus(gly(sp(I,range(752,832),262,-1),3.),10),F['armR'][-1:]])
hn=A((455,142),(468,146.5),(490,150),(520,152),(547,152.4),(574,152),(604,150),(627,146.5),(640,142)); B['neck']=(hn*[-1,1]+[1088,0])[::-1]; B['neckP']=B['neck'].copy(); B['topb']=((hn*[.9,1]+[54.7,-18])*[-1,1]+[1088,0])[::-1]; B['NL'],B['NR']=B['neck'][0],B['neck'][-1]
B['shL']=np.vstack([B['armL'][-1:],aus(gly(sp(I2,range(270,352),255,-1),3.),10),A((378,153),(405,147.5),(428,144)),B['neck'][:1]]); B['shR']=np.vstack([B['neck'][-1:],A((655,143.5),(680,147),(705,152.5)),aus(gly(sp(I2,range(736,812),255,-1),3.),10),B['armR'][-1:]])
# Kapuze (Pixel): B Unterkante auf dem Stoff, A Öffnungskante von der Seite zur Mitte, AU Seitenumriss, W Wulst des inneren Kragens: (x der Kante A, x, y, Tiefe)
from lage import YV
H=dict(
 Bl=A((362,171),(370,175),(385,182.5),(400,190.5),(425,199.5),(450,208.5),(480,219),(500,226.5),(520,232.5),(538,238),(548,241)),
 Al=A((387.5,88),(392.5,101),(400,113),(411,124),(425,138),(440,150.5),(455,162),(470,172),(485,183),(500,195),(515,206),(530,217),(541,225),(547,229),(552.5,233)),
 Br=A((738,170),(725,177),(700,190),(675,200),(650,208),(625,216.5),(600,222),(580,232),(565,238),(552,242.5),(541,243)),
 Ar=A((717,88),(711,103),(701,114),(690,125),(672,141),(655,155),(638,167),(622,180),(607,192),(590,204),(575,213),(562,222),(550,230.5),(541,243)),
 AUl=A((387.5,88),(385,98),(382.7,106),(379,114),(375.2,122),(372.4,130),(369.8,138),(366.5,146),(362,154),(359.3,162),(362,171)),
 AUr=A((717,88),(719.5,98),(721.5,106),(725,114),(728.3,122),(731.3,130),(734,138),(736.7,146),(740.4,154),(743,162),(738,170)),
 T=A((405,608),(440,606.5),(500,605.5),(560,605.5),(620,606.5),(660,608),(683,610),(690,628),(705,665),(726,716),(738,744),(749,770),(746,792),(741,815),(735,843),(733,860),(357,860),(353,840),(348,815),(344,790),(342.5,776),(352,750),(365,722),(378,695),(391,664),(400,637),(405,618)),
 WL=A((547,547,229,-.080),(530,529,215,-.078),(515,513,203.5,-.074),(500,497,191.5,-.068),(485,481,176,-.060),(470,469,159,-.050),(455,461,142,-.038),(440,455,125,-.026),(425,451,111,-.014),(411,449.5,102,-.004),(400,451,97,.006),(387.5,455,94.5,.014)),
 WR=A((541,541,239,-.082),(550,551,229.5,-.080),(562,563,220,-.077),(575,576,211,-.073),(590,591,200,-.068),(607,606,187,-.060),(622,619,173,-.050),(638,631,156,-.038),(655,641,139,-.026),(672,649,123,-.014),(690,654,109,-.004),(701,655,101,.006),(709,653.5,97,.012),(717,651,94.5,.016)),
 HU=A((368,152),(380,180),(395,201),(410,219),(430,239),(450,256),(470,272),(490,284),(510,291),(537,295.5),(560,290),(590,277),(610,265),(630,252),(650,237),(670,219),(685,203),(700,185),(710,170),(719,152)))   # hinten: Unterkante, abgelesen im ungestreckten Rückenfoto (Zeile+17)/2,756
H['HU'][:,1]=YV((H['HU'][:,1]+17)/2.756); H['HU'][:,0]-=4.
H['EL'],H['ER']=H['T'][20:],H['T'][6:12]
o='# erzeugt von mess.py: Kanten in Pixeln der Arbeitsfläche (lage.py), Vorderbild F, Rückenbild B\nA=lambda *q: np.array(q,float)\n'
for n,Q in (('F',F),('B',B)):
    for k,v in Q.items(): assert np.isfinite(v).all(),(n,k,v[~np.isfinite(v).all(-1)] if v.ndim>1 else v); o+="%s['%s']=%s\n"%(n,k,'A('+','.join('(%g,%g)'%tuple(np.round(p,2)) for p in v)+')' if v.ndim>1 else 'A(%g,%g)'%tuple(v))
o+="for Q in (F,B): Q['SL'],Q['SR'],Q['AL'],Q['AR']=Q['armL'][-1],Q['armR'][-1],Q['armL'][0],Q['armR'][0]\n"
o+='H={}\n'+''.join("H['%s']=%s\n"%(k,'A('+','.join('('+','.join('%g'%z for z in np.round(p,4))+')' for p in v)+')') for k,v in H.items())
open('masse.py','w').write(o); print(len(o),{k:len(v) for k,v in F.items()})
