# Kapuze als eigene Fläche: Spalten laufen vom vorderen linken Lappen über links, hinten, rechts zum rechten Lappen (liegt oben).
# Vorn sind Öffnungskante A, Unterkante B, Seitenumriss und innerer Wulst R im Foto gemessen (masse.py, H). Hinten ergänzt: Beutel mit rundem unteren Rand.
import numpy as np, os
from scipy.interpolate import PchipInterpolator as PC, LinearNDInterpolator as LI, CubicSpline as CS
from scipy.ndimage import gaussian_filter1d as g1, gaussian_filter
A=lambda *q: np.array(q,float); F,B={},{}; exec(open('masse.py').read()); Hd=H
E=lambda k,d: float(os.environ.get(k,d)); K,X0,Y0=870.,544.,518.; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
px=lambda q: np.stack([(np.asarray(q,float)[...,0]-X0)/K,(Y0-np.asarray(q,float)[...,1])/K],-1)
Z=np.load('form.npz'); fl={s:LI(Z['rumpf_%s_X'%s].reshape(-1,3)[:,[0,2]],Z['rumpf_%s_X'%s].reshape(-1,3)[:,1]) for s in 'vh'}
def yk(s,x,z):   # Tiefe des Rumpfs an (x,z), außerhalb: nächster Rand
    v=fl[s](x,z)
    if np.isfinite(v): return float(v)
    P=Z['rumpf_%s_X'%s].reshape(-1,3); return float(P[((P[:,[0,2]]-[x,z])**2).sum(1).argmin(),1])
NO,NT,NI=60,7,56; CY=0.03
def res(P,n): L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.linspace(0,L[-1],n); return np.stack([np.interp(q,L,P[:,k]) for k in range(P.shape[1])],1)
def crv(P,n): P=np.array(P,float); L=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(P,axis=0),axis=1),1e-5))]; return res(PC(L,P,axis=0)(np.linspace(0,L[-1],n*6)),n)
def bogen(P,n=400): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; return PC(L/L[-1],P,axis=0)
UP=A(0,0,1)
def innen(Ap,n,Vt,R,N,Fu,b,dk=0.):   # Kante -> Mulde -> Wulst R -> Nackennaht N -> dunkle Tiefe. b: Breite der Rundung am Wulst
    lip=Ap-n*(0.0060+.0030*dk)-UP*0.0045; o=(Ap-R)*[1,1,0]; o=o/(np.linalg.norm(o)+1e-9); C0=A(0.0035,0.0,0.27)
    return np.vstack([crv([Ap,Ap-n*(0.0030+.0014*dk)+UP*(0.0006+.0030*dk),lip,Vt,R+o*b*0.9-UP*b*0.55,R,R-o*b*0.8-UP*b*0.75,0.5*(R-o*b+N)-UP*0.002,N],NI-14)[:-1],crv([N,N*0.7+Fu*0.3-UP*0.012,Fu,0.4*Fu+0.6*C0,C0],15)])
def halb(sd):   # sd=-1: links im Foto, +1: rechts im Foto
    k='l' if sd<0 else 'r'; a_,b_=Hd['A'+k],Hd['B'+k]
    a_,b_=a_[::-1] if sd<0 else a_[::-1],b_[::-1]
    a_,b_=bogen(a_),bogen(b_)      # von der Mitte zur Seite
    cols=[]; s=np.r_[0,.06,.13,.22,.34,.47,.60,.72,.84,.93,1.] if sd<0 else np.r_[0,.05,.09,.14,.22,.34,.47,.60,.72,.84,.93,1.]
    # Wulst R in Pixeln und seine Tiefe, an der Lage der Kante A (x im Foto) abgelesen
    if sd<0: RT=A((546,546,141,-.080),(520,522,128.2,-.076),(490,491.5,112,-.066),(470,482,101.5,-.056),(455,475,92,-.044),(440,466,80,-.030),(415,452,60.5,-.006),(395,442,49.5,.006),(378,434,45,.016))
    else: RT=A((538,540,152.5,-.082),(548,549.5,141,-.080),(575,575,128,-.074),(590,589.5,122.5,-.070),(600,601,116.5,-.066),(620,612,107,-.056),(640,622,97,-.044),(665,637,79,-.026),(682,650,62,-.008),(700,658,51,.006),(716,662,47,.016))
    o_=np.argsort(RT[:,0]); RT=RT[o_]
    for t in s:
        pa,pb=a_(t),b_(t); w=ss(0.45,1.0,t)
        xb,zb=px(pb); yb=yk('v',xb,zb)-0.0008; xa,za=px(pa); Bp=A(xb,yb,zb)
        # Kante steht vorn auf dem Stoff, zur Seite hin wandert sie nach hinten
        ya=np.interp(t,[0,.15,.35,.55,.75,.90,1.],[-.0785,-.0790,-.0720,-.0550,-.0310,-.0080,.0160]); Ap=A(xa,ya,za)
        n=A(xa-0.0035,(ya-CY)*1.0,0); n=n/(np.linalg.norm(n)+1e-9); L=np.linalg.norm(Ap-Bp); q=np.linspace(0,1,60)
        h=PC([0,.10,.30,.60,.85,1],[0,.0050,.0125,.0150,.0100,0])(q)*np.clip(L/0.045,0.0,1.2)
        P=Ap+(Bp-Ap)*q[:,None]+n*h[:,None]; P[:,2]-=0.0035*np.clip(L/0.045,0,1)*np.sin(np.pi*np.clip((q-.6)/.4,0,1))
        if w>0:   # Seite: gemessener Umriss mit Querfalte
            U=res(px(Hd['AU'+k]),60); zq=np.linspace(0,1,60); mu=np.c_[U[:,0],Ap[1]+(Bp[1]-Ap[1])*zq-0.020*np.sin(np.pi*zq)*(1-w),U[:,1]]; dx=U[:,0]-np.interp(zq,[0,1],U[[0,-1],0]); dz=U[:,1]-np.interp(zq,[0,1],U[[0,-1],1])
            Pm=Ap+(Bp-Ap)*zq[:,None]; Pm[:,0]+=dx; Pm[:,2]+=dz; Pm=Pm+n*(h*(1-w))[:,None]; P=P*(1-w)+Pm*w; _sr=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; P=P-n*(w*0.0065*np.clip(1-_sr/0.014,0,1)**2)[:,None]   # Ecke der Öffnungskante rund

        O=res(P,NO); Tl=crv([Bp,Bp-n*0.007-UP*0.002,Bp-n*0.016-UP*0.006],NT+1)[1:]
        r=np.array([np.interp(pa[0],RT[:,0],RT[:,i]) for i in (1,2,3)]); rx,rz=px(r[:2]); R=A(rx,r[2],rz); lay=(.0045 if sd<0 else 0)*(1-ss(0.02,0.16,t)); 
        for q_ in (O,Tl): q_[:,1]+=lay*np.linspace(0.4,1,len(q_)) if q_ is O else lay
        Ap=O[0].copy(); R[1]=max(R[1],Ap[1]+0.0030) if t<.5 else R[1]
        d=np.linalg.norm(Ap-R); Vt=0.5*(Ap-n*0.006+R); Vt[2]=min(Ap[2],R[2])-np.interp(d,[0.004,0.02,0.045,0.08],[0.002,0.008,0.030,0.075])
        N=PC([0,.2,.5,.8,1.],[[.0035+sd*.004,-.070,za_] for za_ in ()] or A((.0035+sd*.006,-.066,.420),(.0035+sd*.036,-.060,.436),(.0035+sd*.076,-.034,.462),(.0035+sd*.090,-.004,.473),(.0035+sd*.090,.014,.476)),axis=0)(t); N[2]=min(N[2],R[2]-0.004)
        Fu=N*[.95,.95,1]-UP*0.075; cols.append((O,Tl,innen(Ap,n,Vt,R,N,Fu,np.interp(d,[0.004,.03,.06],[0.0012,.007,.011]),w)))
    sA,sB,sP=cols[-1][0][0],cols[-1][0][-1],cols[-1][0]
    # hinten: Winkel 90 (Seite) .. 0 (Mitte), Polarlage um (0.0035, CY)
    c0=A(0.0035,CY); ph=A(76,62,48,35,23,11,0); r90=np.hypot(sA[0]-c0[0],sA[1]-CY); zA90=sA[2]
    rA=PC([0,20,45,65,90],[.083,.093,.123,.159,r90])(ph); zA=PC([0,20,45,65,90],[.5335,.5342,.5360,.5360,zA90])(ph)
    rm=PC([0,20,40,60,78,90],[.128,.138,.164,.193,.208,.207])(ph); zm=PC([0,40,65,90],[.442,.446,.455,.462])(ph)
    U=PC([0,.0625,.118,.163,.190,abs(sB[0]-.0035)],[.303,.316+.002*sd,.350,.390,.420,sB[2]])
    for i,p in enumerate(ph):
        d=A(sd*np.sin(np.radians(p)),np.cos(np.radians(p)),0); lo,hi=0.03,0.24
        for _ in range(40):
            r=0.5*(lo+hi); x=min(abs(r*d[0]),abs(sB[0]-.0035)); y=yk('h',.0035+sd*x,float(U(x)))
            if CY+r*d[1]<y: lo=r
            else: hi=r
        zb=float(U(min(abs(r*d[0]),abs(sB[0]-.0035)))); a,za=rA[i],zA[i]; b=r; m,zM=max(rm[i],b+.012),max(zm[i],zb+.03)
        q=np.linspace(0,np.pi/2,60); up=np.c_[a+(m-a)*np.sin(q)**0.92,zM+(za-zM)*np.cos(q)**1.05]; t=np.linspace(0,1,40)[:,None]; bz=(1-t)**3*A(m,zM)+3*(1-t)**2*t*A(m+.001,zM-0.42*(zM-zb))+3*(1-t)*t*t*A(b+0.42*(m-b),zb+0.004)+t**3*A(b-0.001,zb)
        pl=np.vstack([up,bz[1:]]); w3=lambda q: np.c_[.0035+q[:,0]*d[0],CY+q[:,0]*d[1],q[:,1]]; O=res(w3(pl),NO)
        v=ss(90,48,p)*0+ss(48,90,p)   # nahe der Seite an den gemessenen Umriss angleichen
        dv=sP-(sP[0]+(sP[-1]-sP[0])*np.linspace(0,1,NO)[:,None]); Os=O[0]+(O[-1]-O[0])*np.linspace(0,1,NO)[:,None]+dv; O=O*(1-v*.8)+Os*v*.8
        Tl=crv(np.vstack([O[-1],w3(A((b-0.010,zb+0.004),(b-0.022,zb+0.010)))]),NT+1)[1:]
        x_=.0035+sd*np.interp(p,[0,30,60,90],[0,.062,.098,.118 if 0 else abs((RT[0,1] if sd<0 else RT[-1,1])-X0-3)/K]); R=A(x_,np.interp(p,[0,30,60,90],[.054,.050,.036,.016]),np.interp(p,[0,30,60,90],[.5478,.5475,.5470,(Y0-(45 if sd<0 else 47))/K])); R[2]=np.where(p<62,(Y0-np.interp(x_*K+X0,[430,440,465,493,515,540,575,592,620,650,660],[42,40.8,41,43.2,42.4,41,43.9,43.2,40.8,41,43]))/K+.0008,R[2])
        N=A(.0035+sd*np.interp(p,[0,30,60,90],[0,.046,.076,.090]),np.interp(p,[0,30,60,90],[.050,.046,.034,.014]),.4775); Fu=N*[.95,.95,1]-UP*0.075; Ap=O[0]; dd=np.linalg.norm(Ap-R); Vt=0.5*(Ap+R); Vt[2]=min(Ap[2],R[2])-0.070
        cols.append((O,Tl,innen(Ap,d,Vt,R,N,Fu,.011,1.)))
    X=np.array([np.vstack(c) for c in cols]); dl=np.r_[0,np.cumsum(0.5*np.linalg.norm(np.diff(X[:,0],axis=0),axis=1)+0.5*np.linalg.norm(np.diff(X[:,NO//2],axis=0),axis=1))]
    n=int(round(dl[-1]/0.0045)); q=np.linspace(0,dl[-1],n); Y=PC(dl,X,axis=0)(q); wt=ss(0.004,0.03,q)[:,None,None]; wt[-6:]=1
    Yp=np.concatenate([2*Y[:1]-Y[1:25][::-1],Y,(Y[-25:-1]*[-1,1,1]+[.007,0,0])[::-1]]); Yg=g1(Yp,3.0,axis=0)[24:-24]; Yg[:,NO+NT:]=g1(Yp,5.0,axis=0)[24:-24][:,NO+NT:]; Yg[:,NO+NT]=Yg[:,0]
    # vordere Kanten bleiben auf dem Foto, der Rest wird geglättet
    return Y*(1-wt)+Yg*wt
Yl,Yr=halb(-1),halb(1); m_=0.5*(Yl[-1]+Yr[-1]); 
for Q in (Yl,Yr): Q+= (m_-Q[-1])[None]*np.exp(-(np.arange(len(Q))[::-1]/12.)**2)[:,None,None]
P=np.concatenate([Yl,Yr[::-1][1:]]); nc=len(P); hint=len(Yl)-1
for k in range(3): P[hint-20:hint+21,:,k]=g1(P[hint-32:hint+33,:,k],4,axis=0)[12:-12]
_i=np.arange(nc); _lz=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,NO//2],axis=0),axis=1))]; _hw=ss(.015,.07,P[:,NO//2,1])[:,None,None]   # hinten kräftig glätten: keine Stützspalten sichtbar
_Pg=g1(P,9,axis=0,mode='nearest'); P=P*(1-_hw)+_Pg*_hw; OUT,INN=P[:,:NO+NT].copy(),P[:,NO+NT:].copy()
nrm=lambda Q: (lambda n: n/(np.linalg.norm(n,axis=2,keepdims=True)+1e-12))(np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0)))
Nn=nrm(OUT); sg=np.sign(((OUT-A(.0035,CY,0))*[1,1,0]*Nn)[:,NO//2].sum()); Nn=Nn*sg; Nn=np.stack([gaussian_filter(Nn[...,k],1.5) for k in range(3)],-1)
S=np.concatenate([np.zeros((nc,1)),np.cumsum(np.linalg.norm(np.diff(OUT,axis=1),axis=2),1)],1); sm=S[:,NO-1:NO]; al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(OUT[:,NO//3],axis=0),axis=1))]; bk=ss(0.02,0.08,OUT[:,NO//2,1])[:,None]
# weiche Falten hinten, Kante mit umgeschlagenem Saum, zwei Teilungsnähte
rg=np.random.default_rng(7); n1=gaussian_filter(rg.standard_normal((nc,NO+NT)),(11,12)); n1/=n1.std(); env=ss(.02,.07,S)*(1-ss(.72,.97,S/np.maximum(sm,1e-3))); X_,Z_=OUT[...,0]-.0035,OUT[...,2]
def ln(x0,z0,x1,z1,w): d=A(x1-x0,z1-z0); L=np.hypot(*d); d=d/L; qx,qz=np.abs(X_)-x0,Z_-z0; t=np.clip(qx*d[0]+qz*d[1],0,L); return np.exp(-((qx-t*d[0])**2+(qz-t*d[1])**2)/w**2)
rg_=0; fal=(-ln(.150,.490,.075,.380,.020)+.55*ln(.178,.455,.108,.365,.018)+.40*np.exp(-(X_/.05)**2-((Z_-.44)/.03)**2)-.35*np.exp(-(X_/.06)**2-((Z_-.495)/.018)**2))*env*bk
nah=np.exp(-((np.abs(X_)-.058)/.0032)**2)*ss(.002,.008,S)*bk; wid=ss(.030,.05,sm)
_a=(al-al[hint])[:,None]+0*S
def zug(a0,z0,a1,z1,w,st=1.,bg=0.):   # Zugfalte: weiche Rinne mit Wulst daneben, läuft an beiden Enden aus
    d=A(a1-a0,z1-z0); L=np.hypot(*d); d=d/L; qa,qz=_a-a0,Z_-z0; t=(qa*d[0]+qz*d[1])/L; r=(-qa*d[1]+qz*d[0]+.10*L*(t-.5)**2*bg-.025*L*bg)*(-1 if d[0]<0 else 1); e=np.where((t>0)&(t<1),np.sin(np.pi*np.clip(t,0,1)),0)**1.4*1.1; return st*e*(-np.exp(-(r/w)**2)+.60*np.exp(-((r-1.7*w)/(1.25*w))**2)+.25*np.exp(-((r+1.9*w)/(1.3*w))**2))
fz=(zug(.365,.458,.130,.418,.0100,.95,1)+zug(.310,.442,.040,.352,.0120,1.15,1)+zug(.250,.400,.060,.335,.009,.6)
   +zug(-.370,.456,-.110,.440,.0095,.85)+zug(-.315,.440,-.050,.372,.0120,1.15,1)+zug(-.230,.395,.020,.328,.010,.75,1)
   +zug(-.100,.400,.080,.384,.012,.7)+zug(-.040,.462,.150,.470,.014,.4))
fz=gaussian_filter(fz,(2.5,1.5))
env2=ss(.008,.035,S)*(1-ss(.86,.985,S/np.maximum(sm,1e-3)))*ss(-.045,-.005,OUT[...,1])
_ru=np.exp(-(np.maximum(np.abs(_a)-.085,0)/.055)**2); fz=fz*env2; fzl=fz*.68*_ru   # am hinteren Umriss ruhig: die Falte dort nur in Schattierung und Normalen
off=.0066*(fz-fzl)+.0014*n1*env*bk; off[:,NO-1:]=0; OUT=OUT+Nn*off[...,None]; INN[:,0]=OUT[:,0]; _kr=int(np.argmax(INN[hint,:,2])); _wx=INN[:,_kr:_kr+1,0]*K+X0; INN[...,2]+=1.0*(np.interp(_wx,[430,440,465,493,515,540,575,592,620,650,660],[0,.8,.7,-1.5,-.7,.8,-2.0,-1.4,1.1,.8,0])/K)*np.exp(-((np.arange(INN.shape[1])-_kr)/6.)**2)*ss(.0,.03,INN[:,_kr:_kr+1,1])
SI=np.concatenate([np.zeros((nc,1)),np.cumsum(np.linalg.norm(np.diff(INN,axis=1),axis=2),1)],1)
np.savez('haube.npz',OUT=OUT,INN=INN,S=S,SI=SI,al=al,FZ=fz,FZL=fzl,NO=NO,NT=NT,NI=NI,hint=hint,kR=int(np.argmax(INN[hint,:,2])))
print('Kapuze',OUT.shape,INN.shape,'z max %.3f'%P[...,2].max(),'Länge %.2f'%al[-1],'Höhe max %.3f'%S[:,-1].max(),'innen %.3f'%SI[:,-1].max())
