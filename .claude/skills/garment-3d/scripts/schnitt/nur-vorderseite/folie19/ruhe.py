# Letzter Schritt der Form: Saum rund im Umlauf, dann Umriss von Ärmeln, Achsel und Bauch entspannen (Taubin, nur in Normalenrichtung, damit die Textur liegen bleibt)
from scipy.sparse import coo_matrix,diags
from scipy.sparse.csgraph import connected_components
_vv,_hh=out['rumpf_v']['X'],out['rumpf_h']['X']
for X_ in (_vv,_hh):   # Saum: voller Bogen neben der Seitennaht statt schräger Ecke
    W_=np.where(X_[...,0]>0,X_[:,-1:,0],-X_[:,:1,0]); D_=gaussian_filter1d(np.abs(X_[:,X_.shape[1]//2,1]),22,mode='nearest')[:,None]; a_,b_=np.clip(np.abs(X_[...,0])/np.maximum(W_,1e-6),0,1.2),np.clip(np.abs(X_[...,1])/np.maximum(D_,1e-6),0,1.2); n_=2.3
    s_=np.power(np.maximum(a_**n_+b_**n_,1e-9),-1/n_); w_=np.maximum((1-ss(-0.24,0.10,X_[...,2]))*ss(0.30,0.60,a_),(1-ss(-0.41,-0.27,X_[...,2]))*ss(0.02,0.16,a_)); f_=1+np.clip(s_-1,-0.02*(a_<.7),0.12)*w_; X_[...,0]*=f_; X_[...,1]*=f_; print('Saum voller mm',round(float(((f_-1)*np.abs(X_[...,0])).max()*1e3),1))
_nm=['rumpf_v','rumpf_h','arm_vL','arm_vR','arm_hL','arm_hR']; _A=[out[k]['X'] for k in _nm]; _P=np.vstack([a.reshape(-1,3) for a in _A]); _of=np.cumsum([0]+[a.shape[0]*a.shape[1] for a in _A])
_pa=_KD(_P).query_pairs(3e-5,output_type='ndarray'); N0=len(_P); _,_lab=connected_components(coo_matrix((np.ones(len(_pa)),(_pa[:,0],_pa[:,1])),(N0,N0)),directed=False); M=_lab.max()+1
_zn=np.bincount(_lab,minlength=M); V=np.stack([np.bincount(_lab,_P[:,k],minlength=M)/_zn for k in range(3)],1); _E=[]; _T=[]
for k,a in enumerate(_A):
    ii=(_of[k]+np.arange(a.shape[0]*a.shape[1])).reshape(a.shape[:2]); I_=_lab[ii]; _E+=[np.c_[I_[1:].ravel(),I_[:-1].ravel()],np.c_[I_[:,1:].ravel(),I_[:,:-1].ravel()]]; q=np.stack([I_[:-1,:-1],I_[:-1,1:],I_[1:,1:],I_[1:,:-1]],-1).reshape(-1,4); q=q if _nm[k].split('_')[1][0]=='v' else q[:,::-1]; _T+=[q[:,[0,1,2]],q[:,[0,2,3]]]
_E=np.unique(np.sort(np.vstack(_E),1),axis=0); _E=_E[_E[:,0]!=_E[:,1]]; _T=np.vstack(_T); l_=np.maximum(np.linalg.norm(V[_E[:,0]]-V[_E[:,1]],axis=1),1.0e-3); g_=1/l_
S_=coo_matrix((np.r_[g_,g_],(np.r_[_E[:,0],_E[:,1]],np.r_[_E[:,1],_E[:,0]])),(M,M)).tocsr(); S_=diags(1/np.maximum(np.asarray(S_.sum(1)).ravel(),1e-12))@S_
_w=[]   # wo geglättet wird
_loch=np.vstack([_A[2][0],_A[3][0],_A[4][0],_A[5][0]]); _kl=_KD(_loch); _ks=_KD(seam)
for k,a in enumerate(_A):
    if k>1: r_=np.arange(a.shape[0])[::-1]; w=np.repeat(ss(0,18,r_)[:,None],a.shape[1],1)
    else:
        z=a[...,2]; W_=np.where(a[...,0]>0,a[:,-1:,0],-a[:,:1,0]); t=np.abs(a[...,0])/np.maximum(W_,1e-6); d=_kl.query(a)[0]; w=np.exp(-(d/0.040)**2); w=np.maximum(w,ss(0.42,0.64,t)*ss(-0.26,-0.22,z)*(1-ss(0.17,0.25,z))); w=np.maximum(w,float(os.environ.get('TEE_RUHE','0.55'))*ss(-0.26,-0.23,z)*(1-ss(-0.10,-0.03,z))); w=w*ss(0.03,0.08,_ks.query(a)[0]); w[0]=0
    _w.append(w.ravel())
_w=np.concatenate(_w); w=np.full(M,9.); np.minimum.at(w,_lab,_w); w=w[:,None]; V0=V.copy(); ws=np.clip(w*4,0,1)
def _nor(V): n=np.cross(V[_T[:,1]]-V[_T[:,0]],V[_T[:,2]]-V[_T[:,0]]); N=np.zeros_like(V); [np.add.at(N,_T[:,j],n) for j in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
for it in range(int(os.environ.get('TEE_TAUB','900'))):
    if it%60==0: Nn=_nor(V)
    for l in (0.5,-0.5): d=(S_@V-V); d=Nn*(d*Nn).sum(1,keepdims=True); V=V+l*ws*d
V=V0+(V-V0)*w; print('Umriss entspannt mm',round(float(np.linalg.norm(V-V0,axis=1).max()*1e3),2)); _P2=_P+(V-V0)[_lab]
for k,a in enumerate(_A): a[...]=_P2[_of[k]:_of[k+1]].reshape(a.shape)
