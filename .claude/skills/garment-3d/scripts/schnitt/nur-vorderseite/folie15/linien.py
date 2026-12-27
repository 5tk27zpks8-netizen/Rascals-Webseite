# Schriftzug RASCALS als Linienzüge in Fotopixeln, jede Kante wird auf die Linie im Foto eingerastet. Offene Züge enden an der Achselfalte.
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter
Z=dict(
R_a=([(132,156.8),(100.5,187.5),(93.1,197.3),(97,222.8),(101.1,217.8),(106.4,255.6),(111.4,299),(114.2,321),(116.6,337.3)],0),
R_b=([(133.6,153.4),(144.7,166.2),(148,225.6),(138.6,249.5),(147.7,283.4),(152.3,281.4),(154.2,304.5),(137,317.8),(133.3,300)],0),
R_c=([(131.8,186.2),(116.2,202.8),(121.4,245.6),(132.5,234)],0), R_d=([(131.8,265),(123.6,270.6),(127.2,293.4)],0),
A1=([(170.3,130),(193.6,121.2),(213,242.3),(217.7,241.2),(219.2,266.7),(193.6,277.8),(192.5,252.3),(196.4,249.5),(193.9,236.7),(178,244),(177.7,258.4),(182.5,257.3),(182.5,283.4),(159.7,298.4),(158,271.2),(162.2,268.4)],1),
A1i=([(183.6,169),(190.3,212.3),(180.8,217.8)],1),
S1=([(262.5,104.5),(275,119),(274.8,144.5),(257.2,146.7),(256.5,131.3),(240.7,133.5),(240.7,169.5),(265,166),(275.7,180),(275.5,239.5),(265.5,256),(235,262.3),(223.7,250),(223.3,222.3),(240.7,218),(241.5,234),(257.5,230.7),(257.2,192.5),(235,196.7),(222.8,184),(222.7,127),(234.5,109)],1),
C=([(295,103),(324,103.3),(335.8,118.5),(335.5,144.7),(318,144.5),(317.5,127.8),(301.7,127.8),(301.5,227.3),(317,227.5),(317.5,208.8),(335.3,209.5),(334.8,238.5),(323.7,254),(294.8,253.7),(283.5,238),(283.5,119)],1),
A2=([(364.3,107),(386.4,111),(399.9,241.4),(403.6,245.1),(402.4,270.1),(376.4,261.4),(377,237.6),(381.6,237),(381,222),(364.5,218),(362.9,231.4),(367.3,233.9),(366.7,259.5),(340.4,255.5),(341,228.3),(345.8,228.3)],1),
A2i=([(373.6,150.8),(377.9,197),(368,195)],1),
L=([(415.1,120),(441.6,130),(440.5,155.8),(435.5,153.9),(430.7,257),(443.9,265),(445.1,247),(460.1,257.6),(456.4,300),(430,284),(408.9,272.6),(409.5,247.6),(414.1,248.9),(418.9,146),(414.2,143.9)],1),
S_a=([(490.9,160),(483.2,155),(472.6,165.7),(468.5,221.4),(471.4,232),(477,245),(490.9,258.2)],0), S_b=([(490.5,187.3),(488.5,186.5),(486,224),(491,229.5)],0),
S_c=([(491.7,301.4),(480.7,292.6),(481.4,273.9),(465.1,262.6),(462.6,292),(470.1,312.6),(493,331.4)],0),
S_d=([(490.8,166),(502,173.3),(511.4,181.4),(521,200.7),(517,231.4),(501.4,218.3),(502.6,204.5),(490.8,194.6)],0),
S_e=([(490.7,236.4),(502,243.3),(507.6,252),(511.1,264.5),(509.5,279.5),(505.1,305.7)],0))
a=np.array(Image.open('roh_7.png').convert('RGB')).astype(float).max(-1); lo=gaussian_filter(np.minimum(a,60),5); q=np.clip((a-lo*.8)/(lo*1.6+12),0,1.5); smp=lambda P: map_coordinates(q,[P[...,1],P[...,0]],order=1,mode='nearest')
def rast(V,zu):
    V=np.array(V,float)
    for w in (2.2,1.4,1.0):
        n=len(V); K=[]; m=n if zu else n-1
        for i in range(m):
            A,B=V[i],V[(i+1)%n]; d=B-A; ln=np.hypot(*d); t=d/ln; nn=np.array([-t[1],t[0]]); mr=min(2.0,ln*.28); s=np.linspace(mr,ln-mr,max(int(ln*2),5)); o=np.linspace(-w,w,17); P=A+s[:,None,None]*t+o[None,:,None]*nn; v=np.maximum(smp(P)-0.12,0)**2; g=v.sum(1); ok=g>1e-3
            if ok.sum()<3: K.append((A,t)); continue
            c=(v*o).sum(1)[ok]/g[ok]; ss_=s[ok]; W=np.sqrt(np.minimum(g[ok],np.median(g[ok])))
            if ln<9: k=0; b=np.average(c,weights=W)
            else: k,b=np.polyfit(ss_,c,1,w=W)
            p0=A+b*nn; d2=t+k*nn; K.append((p0,d2/np.hypot(*d2)))
        N=V.copy()
        for i in range(n):
            if not zu and i in (0,n-1): p,t=K[0] if i==0 else K[-1]; N[i]=p+t*((V[i]-p)@t); continue
            (p,t),(r,u)=K[(i-1)%m if zu else i-1],K[i%m]; det=t[0]*u[1]-t[1]*u[0]
            if abs(det)<0.12: N[i]=0.5*(p+t*((V[i]-p)@t)+r+u*((V[i]-r)@u)); continue
            e=r-p; x=p+t*(e[0]*u[1]-e[1]*u[0])/det; N[i]=x if np.hypot(*(x-V[i]))<2.6 else V[i]
        V=N
    return V
if __name__=='__main__':
    import cv2; O={k:rast(*v) for k,v in Z.items()}
    # über die Achselfalte hinweg treffen sich Rumpf- und Ärmelteil einer Linie (im Foto liegt dazwischen verdeckter Stoff)
    def an(k,i,p,x):
        v=O[k]; e,q=v[i],v[1 if i==0 else -2]; t=(x-q[0])/(e[0]-q[0]); m=q+(e-q)*t; O[k]=np.vstack([[p],[m],v[1:]]) if i==0 else np.vstack([v[:-1],[m],[p]])
    an('S_d',0,(490.6,160.4),503.); an('S_d',-1,(490.6,188.6),498.); an('S_e',0,(488.,227.),498.); an('R_a',0,(132.2,154.6),126.)
    vl=lambda k,d: np.vstack([O[k],O[k][-1]+(O[k][-1]-O[k][-2])/np.hypot(*(O[k][-1]-O[k][-2]))*d])
    O['R_b2']=np.array([O['R_b'][-2],O['R_b'][-1],O['R_b'][-1]+(O['R_b'][-1]-O['R_b'][-2])*.9]); O['R_b']=O['R_b'][:-1]
    for k,d in (('S_a',4),('S_c',5),('S_b',2.5),('R_c',4),('R_a',10),('R_d',46)): O[k]=vl(k,d)
    v=O['S_c']; O['S_c']=np.vstack([[v[0]+(v[0]-v[1])*.06],v])
    O['S_e']=np.vstack([O['S_e'],[(503.8,320),(499.2,336.4),(488,327.2)]]); O['S_f']=np.array([(487,254.6),(494.2,260.9),(493.6,285),(493.4,303.5),(485,297)]); O['R_g']=np.array([(131.0,186.6),(134.4,189.6),(135.6,226.5),(133.0,234.8)]); O['R_b2']=np.vstack([O['R_b2'],[(129.6,266.)]])   # im Foto liegt das im schwarzen Schatten der Falte
    np.savez('linien.npz',**O); Z['R_b2']=([],0); print('Verschiebung max',{k:round(float(np.hypot(*(O[k]-np.array(Z[k][0])[:len(O[k])]).T).max()),1) for k in O if k in Z and len(Z[k][0])==len(O[k])})
    q=np.clip((a-lo*.8)/(lo*1.6+12),0,1.5); k=8; W=cv2.resize((np.clip(q,0,1)*255).astype(np.uint8)[90:345,85:530],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); W=cv2.cvtColor(W,8)
    for n,v in O.items(): cv2.polylines(W,[np.round(((v-[85,90]+.5)*k)*16).astype(np.int32)],bool(Z.get(n,(0,0))[1]),(0,0,255),2,cv2.LINE_AA,4)
    cv2.imwrite('g1.png',cv2.resize(W,None,fx=.55,fy=.55,interpolation=cv2.INTER_AREA))
    p=np.array(Image.open('roh_7.png').convert('RGB')).astype(int); print('Linie C',p[170:175,281:287].mean(0).round().tolist()); print('rot',p[297,221:232].tolist())
