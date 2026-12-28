s=open('haube44.py').read()
def r(a,b):
    global s; assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r("im Foto gemessen (masse.py, H). Hinten ergänzt: Beutel mit rundem unteren Rand.","im Foto gemessen (masse.py, H), hinten Rand und Spitze aus dem Rückenfoto.")
r("A(0.0035,0.0,0.27)","A(0.0035,0.0,0.19)")
i=s.index("    if sd<0: RT="); j=s.index("    for t in s:"); s=s[:i]+"    RT=Hd['WL' if sd<0 else 'WR'].copy(); RT=RT[np.argsort(RT[:,0])]\n"+s[j:]
r("[-.0785,-.0790,-.0720,-.0550,-.0310,-.0080,.0160]","YA")
r("NO,NT,NI=60,7,56; CY=0.03","NO,NT,NI=60,7,56; CY=0.03; YA=[-.0830,-.0850,-.0800,-.0610,-.0350,-.0100,.0160]")
r("A((.0035+sd*.006,-.066,.420),(.0035+sd*.036,-.060,.436),(.0035+sd*.076,-.034,.462),(.0035+sd*.090,-.004,.473),(.0035+sd*.090,.014,.476))","A((.0035+sd*.006,-.066,.316),(.0035+sd*.034,-.060,.336),(.0035+sd*.070,-.034,.372),(.0035+sd*.084,-.004,.394),(.0035+sd*.084,.014,.399))")
r("rA=PC([0,20,45,65,90],[.083,.093,.123,.159,r90])(ph); zA=PC([0,20,45,65,90],[.5335,.5342,.5360,.5360,zA90])(ph)","rA=PC([0,20,35,48,62,76,90],[.098,.101,.107,.121,.149,.1735,r90])(ph); zA=(Y0-np.interp(X0+K*(.0035+sd*rA*np.sin(np.radians(ph))),*RIM.T)-1)/K; zA[0]=zA90")
r("rm=PC([0,20,40,60,78,90],[.128,.138,.164,.193,.208,.207])(ph); zm=PC([0,40,65,90],[.442,.446,.455,.462])(ph)","rm=PC([0,20,40,60,78,90],[.149,.152,.165,.187,.201,.203])(ph); zm=PC([0,40,65,90],[.400,.405,.415,.425])(ph)")
i=s.index("    U=PC([0,.0625"); j=s.index("    for i,p in enumerate(ph):"); s=s[:i]+"    xh=sd*((X0-HU[:,0])/K-.0035); zh=(Y0-HU[:,1]+6*np.exp(-(xh/.10)**2))/K; m_=(xh>-.03)&(xh<abs(sB[0]-.0035)-.012); q=np.argsort(xh[m_]); U=PC(np.r_[xh[m_][q],abs(sB[0]-.0035)],np.r_[zh[m_][q],sB[2]])\n"+s[j:]
r("NO//2+0" if 0 else "def halb(sd):","HU=Hd['HU']; RIM=A((380,96),(387.5,88),(391.5,79),(396,72.5),(401,68),(413,62.5),(425,57.5),(437,55),(449,51),(461,48),(473,45),(485,43),(497,41),(509,40),(521,39),(533,38),(545,37.3),(557,37),(569,37.3),(581,38),(593,39),(605,40.3),(617,42),(629,44),(641,46.7),(653,49.5),(665,53),(677,57),(689,62),(698,65),(704,69),(709,73.5),(713,78.5),(717,88),(724,96))   # Oberkante der Kapuze im Foto\ndef halb(sd):")
i=s.index("        x_=.0035+sd*np.interp(p"); j=s.index("        cols.append((O,Tl,innen(Ap,d,Vt")
s=s[:i]+'''        xs_=abs((RT[0,1] if sd<0 else RT[-1,1])-X0-3)/K; x_=.0035+sd*np.interp(p,[0,30,60,90],[0,.048,.080,xs_]); R=A(x_,np.interp(p,[0,30,60,90],[.054,.050,.036,.016]),(Y0-np.interp(x_*K+X0,[450,475,500,550,600,630,655],[94.5,95,96.5,98,96.5,95,94.5]))/K)
        N=A(.0035+sd*np.interp(p,[0,30,60,90],[0,.044,.072,.084]),np.interp(p,[0,30,60,90],[.050,.046,.034,.014]),.399+.001*np.cos(np.radians(p))); Fu=N*[.95,.95,1]-UP*0.075; Ap=O[0]; dd=np.linalg.norm(Ap-R); Vt=0.5*(Ap+R); Vt[2]=min(Ap[2],R[2])-0.060
'''+s[j:]
r("INN[...,2]+=1.0*(","INN[...,2]+=0.0*(")
i=s.index("rg_=0; fal="); j=s.index("_a=(al-al[hint])"); s=s[:i]+"nah=np.exp(-(X_/.0032)**2)*ss(.002,.008,S)*bk\n"+s[j:]
i=s.index("fz=(zug("); j=s.index("env2="); s=s[:i]+'''# Falten hinten aus dem Rückenfoto: Helligkeit im mittleren Maßstab als Höhe, dazu die Rinne unter dem Saum der Öffnung und die Delle in der Mitte
import cv2
from scipy.ndimage import map_coordinates
I_=cv2.imread('back.png').astype(np.float32).mean(2); _m=(cv2.imread('back_rgba.png',-1)[...,3]>250).astype(np.uint8); _p=np.zeros_like(_m); _u=np.vstack([HU,[[719,0],[368,0]]]); cv2.fillPoly(_p,[np.round(_u).astype(np.int32)],1); _w=cv2.erode(_m*_p,np.ones((5,5))).astype(np.float32); _g=lambda q: gaussian_filter(np.log(I_+6)*_w,q)/np.maximum(gaussian_filter(_w,q),1e-3)
_F=np.clip((_g(4.)-_g(20.))*np.clip(gaussian_filter(_w,5)*2-1,0,1),-.35,.35); fz=map_coordinates(_F,[Y0-Z_*K,X0-OUT[...,0]*K],order=1,mode='nearest')*3.2; fz=gaussian_filter(fz,(1.5,1.2))*ss(0.0,.05,OUT[...,1]-CY)
rin=(-np.exp(-((S-.036)/.0035)**2)+.35*np.exp(-((S-.028)/.005)**2)+.45*np.exp(-((S-.0455)/.007)**2))*ss(.075,.120,OUT[...,1])
fz=fz+.10*rin
'''+s[j:]
r("*(1-ss(.86,.985,S/np.maximum(sm,1e-3)))*ss(-.045,-.005,OUT[...,1])","*(1-ss(.86,.985,S/np.maximum(sm,1e-3)))")
r("Yg=g1(Yp,3.0,axis=0)[24:-24]; Yg[:,NO+NT:]=g1(Yp,5.0,axis=0)[24:-24][:,NO+NT:]","tw=lambda Q,s: (lambda a: a+g1(Q-a,s,axis=0))(g1(Q,s,axis=0)); Yg=tw(Yp,3.0)[24:-24]; Yg[:,NO+NT:]=g1(Yp,5.0,axis=0)[24:-24][:,NO+NT:]")
r("_Pg=g1(P,9,axis=0,mode='nearest')","_Pg=g1(P,7,axis=0,mode='nearest'); _Pg=_Pg+g1(P-_Pg,7,axis=0,mode='nearest')")
r("_hw=ss(.015,.07,P[:,NO//2,1])[:,None,None]","_hw=ss(-.035,.012,P[:,NO//2,1])[:,None,None]")
r("OUT,INN=P[:,:NO+NT].copy(),P[:,NO+NT:].copy()",'''OUT,INN=P[:,:NO+NT].copy(),P[:,NO+NT:].copy()
_dz=(Y0-np.interp(OUT[:,0,0]*K+X0,*RIM.T)-1.5)/K-OUT[:,0,2]; _dz=g1(_dz*ss(-.01,.03,OUT[:,0,1]),3); print('Rand angehoben mm',(_dz.min()*1e3).round(1),(_dz.max()*1e3).round(1))   # Oberkante hinten genau auf die Fotokante
for Q in (OUT,INN): _s=np.concatenate([np.zeros((nc,1)),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2),1)],1); Q[...,2]+=_dz[:,None]*np.exp(-(_s/.060)**2)
for sd in (-1,1):   # Umriss von vorn auf die gemessene Kante bringen (das Glätten zieht ihn sonst ein paar Millimeter ein)
    _U=np.vstack([RIM[RIM[:,1]<87][::1 if sd<0 else -1],Hd['AUl' if sd<0 else 'AUr'][1:-1]]); _U=_U[np.argsort(_U[:,1])]; _U=_U[(sd*(_U[:,0]-X0)>0)]; zt=(Y0-_U[::-1,1])/K; xt=np.abs((_U[::-1,0]-X0)/K-.0035)
    zg=np.linspace(.405,.545,57); X_=sd*(OUT[:,:NO,0]-.0035); mx=np.array([X_[np.abs(OUT[:,:NO,2]-z_)<.004].max() for z_ in zg]); f=g1(np.clip(np.interp(zg,zt,xt)/mx,.96,1.09),5,mode='nearest'); print('Umriss Faktor',f[::6].round(3)); pass
    for Q in (OUT,INN): q=sd*(Q[...,0]-.0035); w=ss(.05,.15,q)*ss(-.06,-.01,Q[...,1]); Q[...,0]+=sd*q*(np.interp(Q[...,2],zg,f)-1)*w''')
r("def halb(sd):","RIM[:,1]+=6.5*np.exp(-((RIM[:,0]-557)/112.)**2)   # Mitte flacher als im Vorderfoto (Rückenfoto ist flacher), sonst steht hinten eine Spitze\ndef halb(sd):")
r("up=np.c_[a+(m-a)*np.sin(q)**0.92,zM+(za-zM)*np.cos(q)**1.05]","_e=1-ss(62,86,p); up=np.c_[a+(m-a)*np.sin(q)**(0.92-.24*_e),zM+(za-zM)*np.cos(q)**(1.05-.30*_e)]")
r("rin=(-np.exp(-((S-.036)/.0035)**2)+.35*np.exp(-((S-.028)/.005)**2)+.45*np.exp(-((S-.0455)/.007)**2))","_zk=OUT[...,2].max(1,keepdims=True)-OUT[...,2]+np.where(S<S[np.arange(nc),OUT[...,2].argmax(1)][:,None],-.05,0)   # Tiefe unter dem Scheitel: Saumnaht liegt überall 31 mm darunter wie im Rückenfoto\nrin=(-np.exp(-((_zk-.031)/.0035)**2)+.35*np.exp(-((_zk-.023)/.005)**2)+.45*np.exp(-((_zk-.0405)/.007)**2))")
r("Q[...,2]+=_dz[:,None]*np.exp(-(_s/.060)**2)","Q[...,2]+=_dz[:,None]*np.exp(-(_s/(.060+.035*ss(.05,.09,OUT[:,:1,1])))**2)")
r("print('Rand angehoben mm',","print('Mitte',(_dz[hint]*1e3).round(1),'Rand angehoben mm',")
r("np.savez('haube.npz',OUT=OUT","np.savez('haube.npz',ZK=_zk,OUT=OUT")
r("UP*(0.0006+.0030*dk)","UP*(0.0006+.0001*dk)")
open('haube.py','w').write(s)
