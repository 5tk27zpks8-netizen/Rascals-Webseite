# Verschluss hinten: halbrunde Oeffnung mit eingefasstem Rand, Stoffriemen und Metallschnalle.
# Flaechenkoordinaten: a = Bogenlaenge ab Mitte hinten (m, + = x), z = Hoehe (m), n = Abstand zur Aussenflaeche.
import numpy as np, os
from scipy.interpolate import RectBivariateSpline
R=0.097; W=float(os.environ.get('CAP_OEFF_B','0.041')); HO=float(os.environ.get('CAP_OEFF_H','0.046')); PW=2.25
ZC=0.0108; SB=0.0200                                   # Riemen: Mittelhoehe, Breite
class Flaeche:
    def __init__(s,P,phi,ss):
        n=len(phi)-1; k=60
        cols=[(-(np.pi+phi[j]),j) for j in range(k,0,-1)]+[(np.pi-phi[n-j],n-j) for j in range(0,k+1)]
        th=np.array([c[0] for c in cols]); Q=P[:,[c[1] for c in cols]]; m=80
        s.zz=P[:m,0,2]; s.ss=ss[:m]; s.th=th
        s.f=[RectBivariateSpline(th,s.ss,Q[:m,:,c].T,kx=3,ky=3,s=0) for c in range(3)]
        g=lambda x:x
        # geglaettete Flaeche fuer den Riemen (ohne Panelnaht)
        from scipy.ndimage import gaussian_filter1d
        s.g=[RectBivariateSpline(th,s.ss,gaussian_filter1d(Q[:m,:,c],5,axis=1,mode='nearest').T,s=0) for c in range(3)]
    def st(s,a,z): return np.asarray(a,float)/R, np.interp(z,s.zz,s.ss)
    def p(s,a,z,n=0.,glatt=False):
        F=s.g if glatt else s.f; t,q=s.st(a,z); z=np.asarray(z,float)
        ev=lambda t,q,**k: np.stack([f.ev(t,q,**k) for f in F],-1)
        X=ev(t,q); X[...,2]+=np.minimum(z,0)
        N=np.cross(ev(t,q,dy=1),ev(t,q,dx=1)); N/=np.linalg.norm(N,axis=-1,keepdims=True); N*=np.sign(N[...,1:2])
        return X+N*np.asarray(n,float)[...,None], N
def ausschnitt(phi,ss,P,F,rand=0.0):
    """Gitter (phi,s) -> Punkte auf die Bogenkante ziehen, Flaechen in der Oeffnung weglassen"""
    PH,SS=np.meshgrid(phi,ss); a=np.where(PH>0,np.pi-PH,-(np.pi+PH))*R; z=np.interp(SS,F.ss,F.zz)
    hint=np.abs(a)<R*1.0; w,h=W+rand,HO+rand
    f=np.where(hint,(np.abs(a)/w)**PW+(z/h)**PW,9.)
    c=0.25*(f[:-1,:-1]+f[1:,:-1]+f[:-1,1:]+f[1:,1:]); weg=c<1
    v_weg=np.zeros(f.shape,bool); v_bl=np.zeros(f.shape,bool)
    for i in (0,1):
        for j in (0,1):
            v_weg[i:f.shape[0]-1+i,j:f.shape[1]-1+j]|=weg; v_bl[i:f.shape[0]-1+i,j:f.shape[1]-1+j]|=~weg
    k=v_weg&v_bl; q=np.maximum(f,1e-6)**(-1/PW); a2=np.where(k,a*q,a); z2=np.where(k,z*q,z)
    t,s2=F.st(a2,z2); P2=P.copy(); P2[k]=F.p(a2[k],z2[k])[0]
    PH2=np.where(k,np.where(PH>0,np.pi-t,-np.pi-t),PH); SS2=np.where(k,s2,SS)
    return P2,PH2,SS2,weg
def bogen(n=161,rand=0.0):
    t=np.linspace(0,np.pi,2001); c,s=np.cos(t),np.sin(t)
    a=-(W+rand)*np.sign(c)*np.abs(c)**(2/PW); z=(HO+rand)*s**(2/PW)
    L=np.concatenate([[0],np.cumsum(np.hypot(np.diff(a),np.diff(z)))]); u=np.linspace(0,L[-1],n)
    return np.interp(u,L,a),np.interp(u,L,z),u
def einfassung(F):
    """Band um die Oeffnungskante: Profil (o = weg von der Oeffnung, n = nach aussen)"""
    a,z,u=bogen(); da=np.gradient(a,u); dz=np.gradient(z,u); l=np.hypot(da,dz); oa,oz=-dz/l,da/l
    B=0.0088
    prof=[(B+.0002,-.0004),(B,.0003),(B-.0010,.0006),(.0055,.0007),(.0030,.0008),(.0012,.0008),(.0000,.0006),(-.0007,-.0002),(-.0009,-.0012),(-.0006,-.0022),(.0004,-.0027),(.0040,-.0028),(B,-.0026)]
    pr=np.array(prof); w=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]); G=[];
    for o,n in prof: G.append(F.p(a+oa*o,z+oz*o,np.full_like(a,n))[0])
    G.append(G[0]); G=np.array(G); G[...,2]=np.maximum(G[...,2],0.0002); w=np.append(w,w[-1]+.0022); return G,u,w
def riemen(F,weg,dicke,sb=None):
    """Geschlossenes Band entlang eines Weges [(a,n)...] der Aussenseite, gerundete Kanten"""
    weg=np.array(weg,float); l=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(weg,axis=0).T))]); u=np.linspace(0,l[-1],max(60,int(l[-1]/0.0006)))
    a,n=np.interp(u,l,weg[:,0]),np.interp(u,l,weg[:,1])
    from scipy.ndimage import gaussian_filter1d
    a,n=[gaussian_filter1d(q,1.6,mode='nearest') for q in (a,n)]; ta,tn=np.gradient(a),np.gradient(n); h=np.hypot(ta,tn); ma,mn=-tn/h,ta/h
    if mn[len(mn)//8]<0: ma,mn=-ma,-mn
    b=sb or SB; r=dicke/2; v=np.linspace(-b/2+r,b/2-r,9); q=[(x,0.) for x in v]
    q+=[(b/2-r+r*np.sin(t),-r+r*np.cos(t)) for t in np.linspace(0.4,np.pi-0.4,5)]
    q+=[(x,-dicke) for x in v[::-1]]; q+=[(-b/2+r-r*np.sin(t),-r-r*np.cos(t)) for t in np.linspace(0.4,np.pi-0.4,5)]
    q.append(q[0])
    G=np.array([F.p(a+ma*d,np.full_like(a,ZC+dz),n+mn*d,True)[0] for dz,d in q]); return G,u,np.array([x[0] for x in q])
def bogenweg(a0,n0,r,t0,t1,k=14): return [(a0+r*np.cos(t),n0+r*np.sin(t)) for t in np.linspace(t0,t1,k)]
def starr(F,a0,n):
    """lokales Koordinatensystem der Schnalle: x = entlang des Riemens, y = hoch, z = nach aussen"""
    C,N=F.p(np.array([a0]),np.array([ZC]),np.array([n]),True); C,N=C[0],N[0]
    X=F.p(np.array([a0+.004]),np.array([ZC]),np.array([n]),True)[0][0]-F.p(np.array([a0-.004]),np.array([ZC]),np.array([n]),True)[0][0]
    X-=N*(X@N); X/=np.linalg.norm(X); Y=np.cross(N,X); s=np.sign(Y[2]); return C,X,Y*s,N
