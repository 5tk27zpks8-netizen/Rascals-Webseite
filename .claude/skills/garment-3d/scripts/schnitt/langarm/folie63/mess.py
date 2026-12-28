# Folie 63 (schwarzer Hoodie, der Katalog zeigt nur den Rücken): Außenkanten automatisch aus dem Rückenfoto. Die Vorderseite hat denselben Umriss gespiegelt;
# Kapuzenöffnung, Tasche und Falten vorn kommen vom Hoodie der Folie 6, per Dünnplatten-Spline auf diesen Umriss verzogen. Schreibt masse.py, roh_front.png, naht.npz-Vorgaben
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
        a=grenze(I,range(AP,y),ip(*g),-d); g0=ip(*g)(y); b=gl(zz(I,range(y+3,int(h[1])-3),(330 if d<0 else 765),d,anf=(g0,y)),1.5)
        P=np.vstack([a[4:-3],b])[::-1]; n=len(b); Q['side'+s]=np.vstack([[h],aus(P[(P[:,1]<h[1]-4)],6)]); Q['side'+s][-1]=Q['arm'+s][0]
        u=(uL if d<0 else uR); xo=x0L if d<0 else x0R; Q['out'+s]=aus(np.vstack([Q['arm'+s][-1:],gl(zz(I,range(int(Q['arm'+s][-1,1])+5,int(u[0][1])-6),xo,d),2.2),[u[0]]]),7)
        c=gl(zz(I,range(y+4,int(u[1][1])-5),(lambda y_: np.interp(y_,[700,800,880,900],[200,170,160,160] if d<0 else [890,915,930,930])),-d,um=None,anf=(g0,y)),1.6); top=a[4:-3]; Q['in'+s]=np.vstack([[Q['arm'+s][0]],aus(top[top[:,1]<y-6],6)[1:],aus(c,5),[u[1]]])
    Q['hem']=np.vstack([[hemL],A(*hem),[hemR]]); Q['cufL']=np.vstack([Q['outL'][-1:],A(*cL),Q['inL'][-1:]]); Q['cufR']=np.vstack([Q['outR'][-1:],A(*cR),Q['inR'][-1:]])

I2=lies('back')
seite(B,I2,((289,395),(290,360),(289.5,330),(287,300),(283,275),(277.5,252),(271,235),(263.5,224),(254,219)),((808,395),(811,360),(813.5,330),(814.5,300),(816,275),(819,252),(824.5,235),(831,224),(840,219)),
 ((395,288),(450,286),(500,283.5),(550,282),(600,280),(650,278.5),(700,277)),((395,808),(450,807),(500,808),(550,810.5),(600,813),(650,815),(705,816)),694,702,(314,931),(778,931),((121.5,939),(200.5,939)),((969.5,937),(891,938)),
 ((322,935),(335,938),(355,940),(380,941),(450,941.5),(545,942),(640,941),(690,939.5),(720,938),(745,936),(765,933.5)),((130,942.5),(145,945.5),(165,946),(182,944.5),(193,942)),((960,942),(945,945.5),(925,946),(908,944),(898,941)),
 lambda y: np.interp(y,[215,262,330,400,600,850,940],[268,255,230,220,165,150,150]),lambda y: np.interp(y,[215,262,330,400,600,850,940],[826,838,855,875,915,930,930]))
nx=lambda P: P*[-1,1]+[1088,0]
yk_=218; xl,xr=[np.nanmean([erst(I2[y],x0,d) for y in (yk_-1,yk_,yk_+1)]) for x0,d in ((275,-1),(818,1))]; print('Schulterecke',xl,xr)   # Ärmelansatz genau auf den gemessenen Umriss legen
B['armL']=np.vstack([B['armL'][:-1],[[xl,yk_]]]); B['armR']=np.vstack([B['armR'][:-1],[[xr,yk_]]])
for s_,x_,d_ in (('L',268,-1),('R',824,1)): q=B['cuf'+s_][0]; y1=int(B['out'+s_][-1,1])-6; m_=gl(zz(I2,range(yk_+3,y1),lambda y: np.interp(y,[215,262,330,400,600,850,940],[268,255,230,220,165,150,150] if d_<0 else [820,838,855,875,915,930,930]),d_),2.2); B['out'+s_]=aus(np.vstack([[[xl if d_<0 else xr,yk_]],m_,B['out'+s_][-1:]]),7)
D6={'np':np,'F':{},'B':{}}; exec(open('m6.py').read(),D6); F6,B6,H6=D6['F'],D6['B'],D6['H']
# ---- Rücken: Schultern und Hals (unter der Kapuze verdeckt)
hn=A((455,121),(468,125.5),(490,129),(520,131),(547,131.4),(574,131),(604,129),(627,125.5),(640,121))+[0,14]; B['neck']=nx(hn)[::-1]; B['neckP']=B['neck'].copy(); B['topb']=nx(hn*[.9,1]+[54.7,-18])[::-1]; B['NL'],B['NR']=B['neck'][0],B['neck'][-1]
obL=aus(gly(sp(I2,range(int(xl)+5,347),240,-1),2.),6); obR=aus(gly(sp(I2,range(746,int(xr)-4),240,-1),2.),6)
# Das Foto ist treppig (echte Bildpunkte 6 px groß): Außenlinie Schulter -> Ärmel als eine Kurve nach Bogenlänge glätten, Rumpfkante am Ärmelspalt ohne Sprung
def bogl(P,s): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; q=np.arange(0,L[-1],1.); Q=np.stack([np.interp(q,L,P[:,k]) for k in (0,1)],1); n=int(3*s); return np.stack([g1(np.pad(Q[:,k],n,mode='reflect',reflect_type='odd'),s)[n:-n] for k in (0,1)],1)
for s_ in 'LR':
    ob=(obL if s_=='L' else obR); ob=ob[np.argsort(ob[:,0])]; ob=ob[::-1] if s_=='L' else ob; o_=B['out'+s_]; W=np.vstack([ob,o_]); a_,b_=bogl(W,15.),bogl(W,26.); w=np.clip((a_[:,1]-250)/80,0,1)[:,None]; G=a_*(1-w)+b_*w
    c_=bogl(W,4.); w=np.clip((c_[:,1]-800)/50,0,1)[:,None]; G=G*(1-w)+c_*w; i=int(np.argmax(G[:,1]>=yk_)); B['arm'+s_][-1]=G[i]
    B['out'+s_]=np.vstack([aus(G[i:-3],7)[:-1],o_[-1:]]); n_=G[:i-3][::7]; n_=n_[(n_[:,0]<346)] if s_=='L' else n_[(n_[:,0]>746)]
    if s_=='L': obL=n_[np.argsort(n_[:,0])]
    else: obR=n_[np.argsort(n_[:,0])]
    S_=B['side'+s_]; y=S_[:,1]; ys=np.arange(y.min(),y.max()+1); x=np.interp(ys,y[::-1],S_[::-1,0]); gg=g1(np.pad(x,60,mode='reflect',reflect_type='odd'),22.)[60:-60]; w=np.clip((ys-440)/60,0,1)*np.clip((850-ys)/40,0,1); x=x*(1-w)+gg*w; S_[1:-1,0]=np.interp(y[1:-1],ys,x)
    I_=B['in'+s_]; m=I_[:,1]<(690 if s_=='L' else 696); I_[1:,0][m[1:]]=np.interp(I_[1:,1][m[1:]],ys,x); y=I_[:,1]; o_=np.argsort(y); yy_=np.arange(y.min(),y.max()+1); xx_=np.interp(yy_,y[o_],I_[o_,0]); gg=g1(np.pad(xx_,30,mode='reflect',reflect_type='odd'),7.)[30:-30]; w=np.clip((yy_-660)/20,0,1)*np.clip((850-yy_)/40,0,1); I_[1:-1,0]=np.interp(y[1:-1],yy_,xx_*(1-w)+gg*w)
B['shL']=np.vstack([B['armL'][-1:],obL,A((375,147),(405,142.5),(428,138.5)),B['neck'][:1]]); B['shR']=np.vstack([B['neck'][-1:],A((655,138),(685,142),(717,147)),obR,B['armR'][-1:]])
# ---- Vorderseite: gespiegelter Umriss
for a,b in (('L','R'),('R','L')):
    for k in ('side','arm','out','in','cuf'): F[k+a]=nx(B[k+b])
F['hem']=nx(B['hem'])[::-1]; t=np.linspace(0,1,41); h=F['hem']; F['hemP']=np.c_[h[0,0]+(h[-1,0]-h[0,0])*t,(h[0,1]+(h[-1,1]-h[0,1])*t)-5.*(1-np.abs(2*t-1)**3.5)]; F['hemP'][[0,-1]]=h[[0,-1]]
yn=lambda y: np.interp(y,[37,95,142,171,233,243,264],[40,87,121,150,212,222,243])   # Höhen der Kapuze Folie 6 -> hier (Kapuze ist flacher)
F['neck']=np.c_[F6['neck'][:,0]-4,np.interp(F6['neck'][:,1],[142,233],[135,216])]; F['topf']=F['neck']*[.9,1]+[54.3,-18]; F['oben']=A((461,103),(543,109),(626,103)); F['NL'],F['NR']=F['neck'][0],F['neck'][-1]
F['shL']=np.vstack([F['armL'][-1:],nx(obR)[::-1],A((371,147),(396,143.5),(424,139.5)),F['neck'][:1]]); F['shR']=np.vstack([F['neck'][-1:],A((661,139.5),(688,143.5),(712,148)),nx(obL)[::-1],F['armR'][-1:]])
# ---- Kapuze hinten: Unterkante im Foto (Saum gegen den schwarzen Schlagschatten), Oberkante automatisch
HU=A((354.5,150),(362,157.5),(375,167),(390,177),(410,190),(430,201),(450,211.5),(470,221),(490,230),(510,237.5),(530,242),(548,243.5),(566,242),(586,236.5),(610,226.5),(632,216),(655,204.5),(678,191.5),(700,178),(718,165.5),(730,156),(737.5,150))
RB=gly(sp(I2,range(400,701),110,-1),3.); print('Oberkante',RB[::50].round(1).tolist())
AB={}
for s,d,x0 in (('L',-1,400),('R',1,690)): AB[s]=gl(zz(I2,range(62,150),x0,d),2.); print('Kapuze seitlich',s,AB[s][::12].round(1).tolist())
RIMh=np.vstack([AB['L'][:14][::-1][:-1:4],RB[::12],AB['R'][:14][::4]]); _r=bogl(RIMh,11.); RIMh=np.vstack([RIMh[:1],_r[8:-8:10],RIMh[-1:]])
# ---- Verzug Folie 6 -> Folie 63 aus einander entsprechenden Kanten
def bog(P,n): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; q=np.linspace(0,L[-1],n); return np.stack([np.interp(q,L,P[:,k]) for k in (0,1)],1)
NZ6=np.load('../sh6/naht.npz'); YS=dict(r=879.,L=885.,R=886.)
def teil(P,y0,y1): P=P[np.argsort(P[:,1])]; y=np.linspace(y0,y1,400); return np.c_[np.interp(y,P[:,1],P[:,0]),y]
qa,qb=[],[]
def paar(a,b,n): qa.append(bog(a,n)); qb.append(bog(b,n))
for s in 'LR':
    sy6=np.interp(F6['side'+s][:,0].mean(),*NZ6['front_r'].T); 
    paar(teil(F6['side'+s],395,860),teil(F['side'+s],395,874),26); paar(teil(F6['side'+s],870,F6['side'+s][0,1]),teil(F['side'+s],886,F['side'+s][0,1]),6)
    for k in ('out','in'): a,b=F6[k+s],F[k+s]; paar(teil(a,a[:,1].min(),855),teil(b,b[:,1].min(),872),26); paar(teil(a,872,a[-1,1]),teil(b,893,b[-1,1]),6)
    paar(F6['arm'+s],F['arm'+s],10); paar(F6['cuf'+s],F['cuf'+s],6)
a,b=F6['shL'],F['shL']; paar(a[a[:,0]<356],b[b[:,0]<346],9); a,b=F6['shR'],F['shR']; paar(a[a[:,0]>748],b[b[:,0]>743],9); paar(F6['hem'],F['hem'],20)
paar(NZ6['front_r'],A((312,880),(545,880),(777,880)),16)
fL,fR=nx(AB['R'])[:],nx(AB['L'])[:]; m=lambda P,y0: P[P[:,1]>=y0]   # Umriss der Kapuze von vorn = von hinten gespiegelt
paar(H6['AUl'][:-1],m(fL,82),12); paar(H6['AUr'][:-1],m(fR,82),12)
R6=A((391.5,79),(401,68),(425,57.5),(461,48),(497,41),(545,37.3),(593,39),(641,46.7),(677,57),(704,69),(713,78.5)); RIMv=nx(RIMh)[::-1]; Rf=RIMv[(RIMv[:,1]<74)]; paar(R6,Rf,14)
paar(H6['Al'][1:],np.c_[H6['Al'][1:,0]-4,yn(H6['Al'][1:,1])],10); paar(H6['Ar'][1:],np.c_[H6['Ar'][1:,0]-6,yn(H6['Ar'][1:,1])],10)
qa,qb=np.vstack(qa),np.vstack(qb); _,i=np.unique(np.round(qa/3),axis=0,return_index=True); qa,qb=qa[i],qb[i]; _,i=np.unique(np.round(qb/3),axis=0,return_index=True); qa,qb=qa[i],qb[i]
from scipy.interpolate import RBFInterpolator as RBF
# Rumpf innen: Punkte wandern anteilig zur Breite mit, damit Tasche und Falten nicht verzerrt werden
f=lambda Q,s,y: np.interp(y,*Q['side'+s][::-1].T[::-1]) if Q['side'+s][0,1]>y else Q['side'+s][0,0]
for y6 in range(300,860,40):
    y=np.interp(y6,[300,395,860],[290,395,874]); g_=lambda Q,s,y: np.interp(y,*(lambda P: P[np.argsort(P[:,1])].T[::-1])(np.vstack([Q['side'+s],Q['arm'+s]])))
    for t in np.linspace(.08,.92,8): qa=np.vstack([qa,[g_(F6,'L',y6)*(1-t)+g_(F6,'R',y6)*t,y6]]); qb=np.vstack([qb,[g_(F,'L',y)*(1-t)+g_(F,'R',y)*t,y]])
zur=RBF(qb,qa-qb,kernel='thin_plate_spline',smoothing=3.); g=np.stack(np.meshgrid(np.arange(0,1088,4.),np.arange(0,1024,4.)),-1); d=g+np.concatenate([zur(q) for q in np.array_split(g.reshape(-1,2),40)]).reshape(g.shape)
from scipy.interpolate import LinearNDInterpolator as LNI
_v=LNI(d.reshape(-1,2),g.reshape(-1,2)); vv=lambda P: _v(np.asarray(P,float)[:,:2]); print('Verzug Rest px',np.quantile(np.abs(vv(qa)-qb),[.5,.95,1],axis=0).round(2).tolist())   # Punkte und Bild benutzen dieselbe Abbildung
H={}
for k in ('Al','Ar','T','EL','ER'): H[k]=vv(H6[k])
for k in ('Bl','Br'): H[k]=vv(H6[k])
H['AUl']=np.vstack([aus(m(fL,82),8)[:-1],H['Bl'][:1]]); H['AUr']=np.vstack([aus(m(fR,82),8)[:-1],H['Br'][:1]]); H['Al'][0],H['Ar'][0]=H['AUl'][0],H['AUr'][0]
for k in ('WL','WR'):
    W=H6[k]; p=vv(np.c_[W[:,1],W[:,2]]); xk=vv(np.c_[W[:,0],np.interp(W[:,0],*(H6['Al'] if k=='WL' else H6['Ar'][::-1]).T)])[:,0]; H[k]=np.c_[xk,p,W[:,3]]
H['HU'],H['RIMh'],H['RIMv']=HU,RIMh,RIMv
# ---- Bild der Vorderseite: Folie 6 verzogen, Navy auf das Schwarz dieses Fotos umgerechnet
from scipy.ndimage import map_coordinates as mc
yy,xx=np.mgrid[0:1024,0:1088]/4.; mx,my=[mc(d[...,k],[yy,xx],order=1,mode='nearest').astype(np.float32) for k in (0,1)]
R=cv2.remap(cv2.imread('../sh6/roh_front.png'),mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=(255,255,255)).astype(np.float32); J=cv2.imread('roh_back.png').astype(np.float32)
al6=cv2.GaussianBlur(cv2.remap(cv2.imread('../sh6/front_rgba.png',-1)[...,3],mx,my,cv2.INTER_LINEAR).astype(np.float32)/255,(0,0),.6)
ro=lambda A_: A_[300:420,310:470] if 0 else A_
pm=cv2.remap(np.load('../sh6/printmask_front.npy').astype(np.float32),mx,my,cv2.INTER_LINEAR); np.save('printmask_front.npy',pm*0)
l=np.log(np.maximum(cv2.inpaint(cv2.GaussianBlur(R,(0,0),.6).mean(2).clip(0,255).astype(np.uint8),(cv2.dilate((pm>.02).astype(np.uint8),np.ones((13,13)))),9,cv2.INPAINT_TELEA).astype(np.float32),6)); l=np.where(cv2.dilate((pm>.02).astype(np.uint8),np.ones((13,13)))>0,cv2.GaussianBlur(l,(0,0),6),l); mo=np.median(l[(al6>.99)&(pm<.05)&(np.abs(xx*4-544)<200)&(yy*4>260)&(yy*4<800)]); mb=cv2.erode(((J.max(2)<30)&(yy*4>690)&(yy*4<860)&(np.abs(xx*4-440)<110)).astype(np.uint8),np.ones((5,5)))>0; ton=np.median(J[mb],0); print('Schwarz im Foto BGR',ton)
from scipy.ndimage import distance_transform_edt as edt
ix=edt(~((al6>.985)&(cv2.erode((al6>.985).astype(np.uint8),np.ones((5,5)))>0)),return_distances=False,return_indices=True); l=l[ix[0],ix[1]]
def poly(Ps,q=8): m_=np.zeros((1024*q,1088*q),np.uint8); [cv2.fillPoly(m_,[np.round((np.array(P,float)[:,:2]+.5)*q*16).astype(np.int32)],255,shift=4) for P in Ps]; return cv2.resize(cv2.GaussianBlur(m_,(0,0),q*1.1),(1088,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
rum=np.vstack([F['hem'],F['sideR'],F['armR'],F['shR'][::-1],F['neck'][::-1],F['shL'][::-1],F['armL'][::-1],F['sideL'][::-1]]); arm=[np.vstack([F['arm'+q][::-1],F['in'+q],F['cuf'+q][::-1],F['out'+q][::-1]]) for q in 'LR']; kap=np.vstack([H['Bl'],H['Br'][::-1],H['AUr'][::-1],RIMv[::-1],H['AUl']])
al=poly([rum]+arm+[kap,np.vstack([F['neck'],[[640,60],[450,60]]])])
S=np.exp((l-mo)*.85)[...,None]*ton; O=S*al[...,None]+J[3,3]*(1-al[...,None]); cv2.imwrite('roh_front.png',O.clip(0,255).astype(np.uint8))
o='# erzeugt von mess.py: Kanten in Pixeln der Arbeitsfläche (lage.py), Vorderbild F, Rückenbild B\nA=lambda *q: np.array(q,float)\n'
for n,Q in (('F',F),('B',B)):
    for k,v in Q.items(): assert np.isfinite(v).all(),(n,k,v[~np.isfinite(v).all(-1)] if v.ndim>1 else v); o+="%s['%s']=%s\n"%(n,k,'A('+','.join('(%g,%g)'%tuple(np.round(p,2)) for p in v)+')' if v.ndim>1 else 'A(%g,%g)'%tuple(v))
o+="for Q in (F,B): Q['SL'],Q['SR'],Q['AL'],Q['AR']=Q['armL'][-1],Q['armR'][-1],Q['armL'][0],Q['armR'][0]\n"
o+='H={}\n'+''.join("H['%s']=%s\n"%(k,'A('+','.join('('+','.join('%g'%z for z in np.round(p,4))+')' for p in v)+')') for k,v in H.items())
open('masse.py','w').write(o); print(len(o),{k:len(v) for k,v in F.items()})
