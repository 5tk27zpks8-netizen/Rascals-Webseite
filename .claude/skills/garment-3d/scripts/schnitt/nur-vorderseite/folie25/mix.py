a=open('../sh17/form.py').read(); b=open('../sh21/form.py').read()
def blk(t,i,j):
    x=t.index(i); return t[x:t.index(j,x)]
def r(o,n):
    global a
    assert a.count(o)==1,(a.count(o),o[:80]); a=a.replace(o,n)
# Körperform
r(blk(a,"        for x0_,b0_,a0_,ph_ in","\n"),blk(b,"        gx_=lambda c_,b_","        for x0_,b0_").rstrip('\n'))
r("h=h*(1-0.85*ss(0.42,0.70,xm_)","h=h*(1-0.55*ss(0.42,0.75,xm_)")
r("h=h+0.0020*np.sin(P[...,0]","h=h+0.0006*np.sin(P[...,0]")
# Kragen
i=a.index("YC=0.018; BV,BH=0.086,0.068"); r(a[i:a.index("\n",i)],blk(b,"E_=lambda k,d: float","\n"))
i=a.index("def w3(xf"); r(a[i:a.index("\n",i)],blk(b,"def w3(xf","    return np.c_[(xf-X0)/K")+"    return np.c_[(xf-X0)/K,YC+sg*d,z]")

HE=blk(b,"# Unter den Halsecken","np.savez('vorher.npz'"); x=a.index("np.savez('vorher.npz'"); a=a[:x]+HE+a[x:]
SG=blk(b,"# Schulterlinie zwischen","# Umriss Schulter ->"); SE=blk(b,"# Seite: die erste Masche","# Der Umriss des Fotos")+blk(b,"# Der Umriss des Fotos","# umgeklappte Maschen"); EN=blk(b,"# umgeklappte Maschen","np.savez(os.environ.get('TEE_AUS'")
x=a.index("_eng=lambda z:"); a=a[:x]+SG+SE+EN+a[x:]
r('pr=tm*np.maximum(1-np.clip(xx_,0,1)**2.5,0)**(1/2.3)','pr=tm*np.where(sh<sm,np.maximum(1-np.clip(xx_,0,1)**2.3,0)**(1/2.0),np.maximum(1-np.clip(xx_,0,1)**2.5,0)**(1/2.3))')
r("    X[...,1]+=sg*d_; o_['D']=o_['D']+d_","    X[...,1]+=sg*d_; X[...,2]+=d_*SA*(1-2*grat(P))/CA; o_['D']=o_['D']+d_   # Höhe im Bild bleibt gleich, wenn sich die Tiefe ändert")
r("Z_=f1*(1-we)+f2*we; V_=Z_-C_","Z_=f1*(1-we)+f2*we; Z_=_uform(Z_,T_,Lk[-1]); V_=Z_-C_")
x=a.index("for c_ in (0,-1):\n    a_,b_=_Xv[NS-1:,c_].copy()"); a=a[:x]+'''def _uform(Z,T,Lg,l1=0.088):   # Armloch unten von der Seite gesehen als rundes U (Halbellipse) statt spitz
    Z=Z.copy(); yc=Z[0,1]; z0=Z[0,2]+0.0015
    for t_ in (T,Lg-T):
        k=np.where(t_<=l1)[0]; e=k[np.argmax(t_[k])]; a=abs(Z[e,1]-yc)*1.01; z1=Z[e,2]; q=np.clip(np.abs(Z[k,1]-yc)/a,0,1); xb=Z[k,0][np.argmax(np.abs(Z[k,0]))]; xc=Z[0,0]; ze=z1-(z1-z0)*(1-q**2.05)**(1/2.05); w=1-ss(0.050,l1,t_[k]); Z[k,2]+=(ze-Z[k,2])*w; s_=np.clip((Z[k,2]-z0)/0.066,0,1); xn=xc+(xb*0.996-xc)*(s_**1.15*(1-.35*s_*(1-s_))); w2=1-ss(0.066,0.088,t_[k]); xn=xn-xb*np.abs(Z[k,1]-yc)/2.2*1.15*(1-ss(0.10,1.0,s_)); Z[k,0]+=(xn-Z[k,0])*w2   # Umriss unten: langer weicher Rücksprung statt abstehendem Lappen
    g=lambda s: np.stack([_gs(Z[:,j],s/(Lg/len(Z)),mode='wrap') for j in range(3)],1); w=(1-ss(0.05,0.10,np.minimum(T,Lg-T)))[:,None]; Z=Z+(g(0.006)-Z)*w; tb=np.minimum(T,Lg-T); w=1-ss(0.10,0.17,tb); Z[:,0]+=(g(0.015)[:,0]-Z[:,0])*w; return Z
'''+a[x:]
x=a.index("_eng=lambda z:"); a=a[:x]+'''# Stoff neben der Kragennaht: fiel auf den ersten Millimetern 5 bis 7 mm steil ab (Spalt unter dem Kragen von der Seite) -> flach auslaufen lassen
from scipy.interpolate import griddata as _gd
_Va=np.vstack([out['rumpf_v']['X'].reshape(-1,3),out['rumpf_h']['X'].reshape(-1,3)]); _A=0.034; _bf=np.full(len(seam),np.nan)
for i_ in range(len(seam)):
    q_=_Va-seam[i_]; t_=np.cross(nor[i_],_du[i_]); u_=-(q_@_du[i_]); b_=q_@nor[i_]; c_=q_@t_; m_=(np.abs(u_-_A)<.03)&(np.abs(c_)<.03)&(np.abs(b_)<.06)
    if m_.sum()>9: _bf[i_]=_gd(np.c_[u_,c_][m_],b_[m_],[(_A,0.)])[0]
_ok=np.isfinite(_bf); _ix=np.arange(len(seam)); _bf=gaussian_filter1d(np.interp(_ix,_ix[_ok],_bf[_ok],period=len(seam)),4,mode='wrap'); print('Stoff am Kragen, Ziel mm',(_bf*1e3).round(0)[::12])
for X_ in (out['rumpf_v']['X'],out['rumpf_h']['X']):
    d_,i_=_KD(seam).query(X_,k=3); w_=1/(d_+5e-4)**2; w_/=w_.sum(-1,keepdims=True); n_=(nor[i_]*w_[...,None]).sum(2); q_=((X_[:,:,None]-seam[i_])*w_[...,None]).sum(2); u_=-(((X_[:,:,None]-seam[i_])*_du[i_]).sum(-1)*w_).sum(-1); b_=(q_*n_).sum(-1); z_=(_bf[i_]*w_).sum(-1)*np.clip(u_/_A,0,1)**0.85
    h_=np.maximum(z_-b_,0)*(1-ss(0.022,_A,u_))*ss(-0.001,0.001,u_)*(d_[...,0]<0.05); h_=gaussian_filter1d(gaussian_filter1d(h_,1.0,axis=0,mode='nearest'),1.0,axis=1,mode='nearest')*ss(0,0.0015,d_[...,0]); X_+=n_*(h_-0.0009*np.exp(-(d_[...,0]/0.0055)**2))[...,None]; print('gehoben max mm',round(float(h_.max()*1e3),1))
_su=np.r_[0:i0+1,i1:out['rumpf_v']['X'].shape[1]]; _m=0.5*(out['rumpf_v']['X'][-1,_su]+out['rumpf_h']['X'][-1,_su]); out['rumpf_v']['X'][-1,_su]=_m; out['rumpf_h']['X'][-1,_su]=_m   # Schulternaht deckungsgleich
'''+a[x:]
r('-0.0045*gx_(0.0,0.034)','-0.0026*gx_(0.0,0.034)')
r('KR[:,0]=_r0-_du*0.0006-nor*0.0005; KR[:,1]=0.5*(seam+_r0)+nor*0.0001','KR[:,0]=_r0-_du*0.0008-nor*0.0020; KR[:,1]=0.5*(seam+_r0)-nor*0.0006   # Unterkante taucht in den Stoff ein')
open('form.py','w').write(a)
