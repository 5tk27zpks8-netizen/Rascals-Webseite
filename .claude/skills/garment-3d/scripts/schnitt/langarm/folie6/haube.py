# Kapuze als eigene Fläche: Spalten laufen vom vorderen linken Lappen über links, hinten, rechts zum rechten Lappen (liegt oben).
# Vorn sind Öffnungskante A, Unterkante B, Seitenumriss und innerer Wulst R im Foto gemessen (masse.py, H), hinten Rand und Spitze aus dem Rückenfoto.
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
NO,NT,NI=60,7,56; CY=0.03; YA=[-.0830,-.0850,-.0800,-.0610,-.0350,-.0100,.0160]
def res(P,n): L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.linspace(0,L[-1],n); return np.stack([np.interp(q,L,P[:,k]) for k in range(P.shape[1])],1)
def crv(P,n): P=np.array(P,float); L=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(P,axis=0),axis=1),1e-5))]; return res(PC(L,P,axis=0)(np.linspace(0,L[-1],n*6)),n)
def bogen(P,n=400): P=np.array(P,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; return PC(L/L[-1],P,axis=0)
UP=A(0,0,1)
def innen(Ap,n,Vt,R,N,Fu,b,dk=0.):   # Kante -> Mulde -> Wulst R -> Nackennaht N -> dunkle Tiefe. b: Breite der Rundung am Wulst
    lip=Ap-n*(0.0060+.0030*dk)-UP*0.0045; o=(Ap-R)*[1,1,0]; o=o/(np.linalg.norm(o)+1e-9); C0=A(0.0035,0.0,0.19)
    return np.vstack([crv([Ap,Ap-n*(0.0030+.0014*dk)+UP*(0.0006+.0001*dk),lip,Vt,R+o*b*0.9-UP*b*0.55,R,R-o*b*0.8-UP*b*0.75,0.5*(R-o*b+N)-UP*0.002,N],NI-14)[:-1],crv([N,N*0.7+Fu*0.3-UP*0.012,Fu,0.4*Fu+0.6*C0,C0],15)])
HU=Hd['HU']; RIM=A((380,96),(387.5,88),(391.5,79),(396,72.5),(401,68),(413,62.5),(425,57.5),(437,55),(449,51),(461,48),(473,45),(485,43),(497,41),(509,40),(521,39),(533,38),(545,37.3),(557,37),(569,37.3),(581,38),(593,39),(605,40.3),(617,42),(629,44),(641,46.7),(653,49.5),(665,53),(677,57),(689,62),(698,65),(704,69),(709,73.5),(713,78.5),(717,88),(724,96))   # Oberkante der Kapuze im Foto
RIM[:,1]+=6.5*np.exp(-((RIM[:,0]-557)/112.)**2)   # Mitte flacher als im Vorderfoto (Rückenfoto ist flacher), sonst steht hinten eine Spitze
def halb(sd):   # sd=-1: links im Foto, +1: rechts im Foto
    k='l' if sd<0 else 'r'; a_,b_=Hd['A'+k],Hd['B'+k]
    a_,b_=a_[::-1] if sd<0 else a_[::-1],b_[::-1]
    a_,b_=bogen(a_),bogen(b_)      # von der Mitte zur Seite
    cols=[]; s=np.r_[0,.06,.13,.22,.34,.47,.60,.72,.84,.93,1.] if sd<0 else np.r_[0,.05,.09,.14,.22,.34,.47,.60,.72,.84,.93,1.]
    # Wulst R in Pixeln und seine Tiefe, an der Lage der Kante A (x im Foto) abgelesen
    RT=Hd['WL' if sd<0 else 'WR'].copy(); RT=RT[np.argsort(RT[:,0])]
    for t in s:
        pa,pb=a_(t),b_(t); w=ss(0.45,1.0,t)
        xb,zb=px(pb); yb=yk('v',xb,zb)-0.0008; xa,za=px(pa); Bp=A(xb,yb,zb)
        # Kante steht vorn auf dem Stoff, zur Seite hin wandert sie nach hinten
        ya=np.interp(t,[0,.15,.35,.55,.75,.90,1.],YA); Ap=A(xa,ya,za)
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
        N=PC([0,.2,.5,.8,1.],[[.0035+sd*.004,-.070,za_] for za_ in ()] or A((.0035+sd*.006,-.066,.316),(.0035+sd*.034,-.060,.336),(.0035+sd*.070,-.034,.372),(.0035+sd*.084,-.004,.394),(.0035+sd*.084,.014,.399)),axis=0)(t); N[2]=min(N[2],R[2]-0.004)
        Fu=N*[.95,.95,1]-UP*0.075; cols.append((O,Tl,innen(Ap,n,Vt,R,N,Fu,np.interp(d,[0.004,.03,.06],[0.0012,.007,.011]),w)))
    sA,sB,sP=cols[-1][0][0],cols[-1][0][-1],cols[-1][0]
    # hinten: Winkel 90 (Seite) .. 0 (Mitte), Polarlage um (0.0035, CY)
    c0=A(0.0035,CY); ph=A(76,62,48,35,23,11,0); r90=np.hypot(sA[0]-c0[0],sA[1]-CY); zA90=sA[2]
    rA=PC([0,20,35,48,62,76,90],[.098,.101,.107,.121,.149,.1735,r90])(ph); zA=(Y0-np.interp(X0+K*(.0035+sd*rA*np.sin(np.radians(ph))),*RIM.T)-1)/K; zA[0]=zA90
    rm=PC([0,20,40,60,78,90],[.149,.152,.165,.187,.201,.203])(ph); zm=PC([0,40,65,90],[.400,.405,.415,.425])(ph)
    xh=sd*((X0-HU[:,0])/K-.0035); zh=(Y0-HU[:,1]+6*np.exp(-(xh/.10)**2))/K; m_=(xh>-.03)&(xh<abs(sB[0]-.0035)-.012); q=np.argsort(xh[m_]); U=PC(np.r_[xh[m_][q],abs(sB[0]-.0035)],np.r_[zh[m_][q],sB[2]])
    for i,p in enumerate(ph):
        d=A(sd*np.sin(np.radians(p)),np.cos(np.radians(p)),0); lo,hi=0.03,0.24
        for _ in range(40):
            r=0.5*(lo+hi); x=min(abs(r*d[0]),abs(sB[0]-.0035)); y=yk('h',.0035+sd*x,float(U(x)))
            if CY+r*d[1]<y: lo=r
            else: hi=r
        zb=float(U(min(abs(r*d[0]),abs(sB[0]-.0035)))); a,za=rA[i],zA[i]; b=r; m,zM=max(rm[i],b+.012),max(zm[i],zb+.03)
        q=np.linspace(0,np.pi/2,60); _e=1-ss(62,86,p); up=np.c_[a+(m-a)*np.sin(q)**(0.92-.24*_e),zM+(za-zM)*np.cos(q)**(1.05-.30*_e)]; t=np.linspace(0,1,40)[:,None]; bz=(1-t)**3*A(m,zM)+3*(1-t)**2*t*A(m+.001,zM-0.42*(zM-zb))+3*(1-t)*t*t*A(b+0.42*(m-b),zb+0.004)+t**3*A(b-0.001,zb)
        pl=np.vstack([up,bz[1:]]); w3=lambda q: np.c_[.0035+q[:,0]*d[0],CY+q[:,0]*d[1],q[:,1]]; O=res(w3(pl),NO)
        v=ss(90,48,p)*0+ss(48,90,p)   # nahe der Seite an den gemessenen Umriss angleichen
        dv=sP-(sP[0]+(sP[-1]-sP[0])*np.linspace(0,1,NO)[:,None]); Os=O[0]+(O[-1]-O[0])*np.linspace(0,1,NO)[:,None]+dv; O=O*(1-v*.8)+Os*v*.8
        Tl=crv(np.vstack([O[-1],w3(A((b-0.010,zb+0.004),(b-0.022,zb+0.010)))]),NT+1)[1:]
        xs_=abs((RT[0,1] if sd<0 else RT[-1,1])-X0-3)/K; x_=.0035+sd*np.interp(p,[0,30,60,90],[0,.048,.080,xs_]); R=A(x_,np.interp(p,[0,30,60,90],[.054,.050,.036,.016]),(Y0-np.interp(x_*K+X0,[450,475,500,550,600,630,655],[94.5,95,96.5,98,96.5,95,94.5]))/K)
        N=A(.0035+sd*np.interp(p,[0,30,60,90],[0,.044,.072,.084]),np.interp(p,[0,30,60,90],[.050,.046,.034,.014]),.399+.001*np.cos(np.radians(p))); Fu=N*[.95,.95,1]-UP*0.075; Ap=O[0]; dd=np.linalg.norm(Ap-R); Vt=0.5*(Ap+R); Vt[2]=min(Ap[2],R[2])-0.060
        cols.append((O,Tl,innen(Ap,d,Vt,R,N,Fu,.011,1.)))
    X=np.array([np.vstack(c) for c in cols]); dl=np.r_[0,np.cumsum(0.5*np.linalg.norm(np.diff(X[:,0],axis=0),axis=1)+0.5*np.linalg.norm(np.diff(X[:,NO//2],axis=0),axis=1))]
    n=int(round(dl[-1]/0.0045)); q=np.linspace(0,dl[-1],n); Y=PC(dl,X,axis=0)(q); wt=ss(0.004,0.03,q)[:,None,None]; wt[-6:]=1
    Yp=np.concatenate([2*Y[:1]-Y[1:25][::-1],Y,(Y[-25:-1]*[-1,1,1]+[.007,0,0])[::-1]]); tw=lambda Q,s: (lambda a: a+g1(Q-a,s,axis=0))(g1(Q,s,axis=0)); Yg=tw(Yp,3.0)[24:-24]; Yg[:,NO+NT:]=g1(Yp,5.0,axis=0)[24:-24][:,NO+NT:]; Yg[:,NO+NT]=Yg[:,0]
    # vordere Kanten bleiben auf dem Foto, der Rest wird geglättet
    return Y*(1-wt)+Yg*wt
Yl,Yr=halb(-1),halb(1); m_=0.5*(Yl[-1]+Yr[-1]); 
for Q in (Yl,Yr): Q+= (m_-Q[-1])[None]*np.exp(-(np.arange(len(Q))[::-1]/12.)**2)[:,None,None]
P=np.concatenate([Yl,Yr[::-1][1:]]); nc=len(P); hint=len(Yl)-1
for k in range(3): P[hint-20:hint+21,:,k]=g1(P[hint-32:hint+33,:,k],4,axis=0)[12:-12]
_i=np.arange(nc); _lz=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,NO//2],axis=0),axis=1))]; _hw=ss(-.035,.012,P[:,NO//2,1])[:,None,None]   # hinten kräftig glätten: keine Stützspalten sichtbar
_Pg=g1(P,7,axis=0,mode='nearest'); _Pg=_Pg+g1(P-_Pg,7,axis=0,mode='nearest'); P=P*(1-_hw)+_Pg*_hw; OUT,INN=P[:,:NO+NT].copy(),P[:,NO+NT:].copy()
_dz=(Y0-np.interp(OUT[:,0,0]*K+X0,*RIM.T)-1.5)/K-OUT[:,0,2]; _dz=g1(_dz*ss(-.01,.03,OUT[:,0,1]),3); print('Mitte',(_dz[hint]*1e3).round(1),'Rand angehoben mm',(_dz.min()*1e3).round(1),(_dz.max()*1e3).round(1))   # Oberkante hinten genau auf die Fotokante
for Q in (OUT,INN): _s=np.concatenate([np.zeros((nc,1)),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2),1)],1); Q[...,2]+=_dz[:,None]*np.exp(-(_s/(.060+.035*ss(.05,.09,OUT[:,:1,1])))**2)
for sd in (-1,1):   # Umriss von vorn auf die gemessene Kante bringen (das Glätten zieht ihn sonst ein paar Millimeter ein)
    _U=np.vstack([RIM[RIM[:,1]<87][::1 if sd<0 else -1],Hd['AUl' if sd<0 else 'AUr'][1:-1]]); _U=_U[np.argsort(_U[:,1])]; _U=_U[(sd*(_U[:,0]-X0)>0)]; zt=(Y0-_U[::-1,1])/K; xt=np.abs((_U[::-1,0]-X0)/K-.0035)
    zg=np.linspace(.405,.545,57); X_=sd*(OUT[:,:NO,0]-.0035); mx=np.array([X_[np.abs(OUT[:,:NO,2]-z_)<.004].max() for z_ in zg]); f=g1(np.clip(np.interp(zg,zt,xt)/mx,.96,1.09),5,mode='nearest'); print('Umriss Faktor',f[::6].round(3)); pass
    for Q in (OUT,INN): q=sd*(Q[...,0]-.0035); w=ss(.05,.15,q)*ss(-.06,-.01,Q[...,1]); Q[...,0]+=sd*q*(np.interp(Q[...,2],zg,f)-1)*w
nrm=lambda Q: (lambda n: n/(np.linalg.norm(n,axis=2,keepdims=True)+1e-12))(np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0)))
Nn=nrm(OUT); sg=np.sign(((OUT-A(.0035,CY,0))*[1,1,0]*Nn)[:,NO//2].sum()); Nn=Nn*sg; Nn=np.stack([gaussian_filter(Nn[...,k],1.5) for k in range(3)],-1)
S=np.concatenate([np.zeros((nc,1)),np.cumsum(np.linalg.norm(np.diff(OUT,axis=1),axis=2),1)],1); sm=S[:,NO-1:NO]; al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(OUT[:,NO//3],axis=0),axis=1))]; bk=ss(0.02,0.08,OUT[:,NO//2,1])[:,None]
# weiche Falten hinten, Kante mit umgeschlagenem Saum, zwei Teilungsnähte
rg=np.random.default_rng(7); n1=gaussian_filter(rg.standard_normal((nc,NO+NT)),(11,12)); n1/=n1.std(); env=ss(.02,.07,S)*(1-ss(.72,.97,S/np.maximum(sm,1e-3))); X_,Z_=OUT[...,0]-.0035,OUT[...,2]
def ln(x0,z0,x1,z1,w): d=A(x1-x0,z1-z0); L=np.hypot(*d); d=d/L; qx,qz=np.abs(X_)-x0,Z_-z0; t=np.clip(qx*d[0]+qz*d[1],0,L); return np.exp(-((qx-t*d[0])**2+(qz-t*d[1])**2)/w**2)
nah=np.exp(-(X_/.0032)**2)*ss(.002,.008,S)*bk
_a=(al-al[hint])[:,None]+0*S
def zug(a0,z0,a1,z1,w,st=1.,bg=0.):   # Zugfalte: weiche Rinne mit Wulst daneben, läuft an beiden Enden aus
    d=A(a1-a0,z1-z0); L=np.hypot(*d); d=d/L; qa,qz=_a-a0,Z_-z0; t=(qa*d[0]+qz*d[1])/L; r=(-qa*d[1]+qz*d[0]+.10*L*(t-.5)**2*bg-.025*L*bg)*(-1 if d[0]<0 else 1); e=np.where((t>0)&(t<1),np.sin(np.pi*np.clip(t,0,1)),0)**1.4*1.1; return st*e*(-np.exp(-(r/w)**2)+.60*np.exp(-((r-1.7*w)/(1.25*w))**2)+.25*np.exp(-((r+1.9*w)/(1.3*w))**2))
# Falten hinten aus dem Rückenfoto: Helligkeit im mittleren Maßstab als Höhe, dazu die Rinne unter dem Saum der Öffnung und die Delle in der Mitte
import cv2
from scipy.ndimage import map_coordinates
I_=cv2.imread('back.png').astype(np.float32).mean(2); _m=(cv2.imread('back_rgba.png',-1)[...,3]>250).astype(np.uint8); _p=np.zeros_like(_m); _u=np.vstack([HU,[[719,0],[368,0]]]); cv2.fillPoly(_p,[np.round(_u).astype(np.int32)],1); _w=cv2.erode(_m*_p,np.ones((5,5))).astype(np.float32); _g=lambda q: gaussian_filter(np.log(I_+6)*_w,q)/np.maximum(gaussian_filter(_w,q),1e-3)
_F=np.clip((_g(4.)-_g(20.))*np.clip(gaussian_filter(_w,5)*2-1,0,1),-.35,.35); fz=map_coordinates(_F,[Y0-Z_*K,X0-OUT[...,0]*K],order=1,mode='nearest')*3.2; fz=gaussian_filter(fz,(1.5,1.2))*ss(0.0,.05,OUT[...,1]-CY)
_zk=OUT[...,2].max(1,keepdims=True)-OUT[...,2]+np.where(S<S[np.arange(nc),OUT[...,2].argmax(1)][:,None],-.05,0)   # Tiefe unter dem Scheitel: Saumnaht liegt überall 31 mm darunter wie im Rückenfoto
rin=(-np.exp(-((_zk-.031)/.0035)**2)+.35*np.exp(-((_zk-.023)/.005)**2)+.45*np.exp(-((_zk-.0405)/.007)**2))*ss(.075,.120,OUT[...,1])
fz=fz+.10*rin
env2=ss(.008,.035,S)*(1-ss(.86,.985,S/np.maximum(sm,1e-3)))
_ru=np.exp(-(np.maximum(np.abs(_a)-.085,0)/.055)**2); fz=fz*env2; fzl=fz*.68*_ru   # am hinteren Umriss ruhig: die Falte dort nur in Schattierung und Normalen
off=.0066*(fz-fzl)+.0014*n1*env*bk; off[:,NO-1:]=0; OUT=OUT+Nn*off[...,None]; INN[:,0]=OUT[:,0]; _kr=int(np.argmax(INN[hint,:,2])); _wx=INN[:,_kr:_kr+1,0]*K+X0; INN[...,2]+=0.0*(np.interp(_wx,[430,440,465,493,515,540,575,592,620,650,660],[0,.8,.7,-1.5,-.7,.8,-2.0,-1.4,1.1,.8,0])/K)*np.exp(-((np.arange(INN.shape[1])-_kr)/6.)**2)*ss(.0,.03,INN[:,_kr:_kr+1,1])
SI=np.concatenate([np.zeros((nc,1)),np.cumsum(np.linalg.norm(np.diff(INN,axis=1),axis=2),1)],1)
np.savez('haube.npz',ZK=_zk,OUT=OUT,INN=INN,S=S,SI=SI,al=al,FZ=fz,FZL=fzl,NO=NO,NT=NT,NI=NI,hint=hint,kR=int(np.argmax(INN[hint,:,2])))
print('Kapuze',OUT.shape,INN.shape,'z max %.3f'%P[...,2].max(),'Länge %.2f'%al[-1],'Höhe max %.3f'%S[:,-1].max(),'innen %.3f'%SI[:,-1].max())
