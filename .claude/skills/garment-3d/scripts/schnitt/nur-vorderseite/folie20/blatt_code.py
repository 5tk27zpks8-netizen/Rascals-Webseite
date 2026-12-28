# Schulterblatt: Mulde zwischen Kragenansatz und Schulterlinie so weit anheben, dass der Umriss in den Schrägansichten als ruhige, leicht hohle Linie läuft
from sil import umriss as _um, ups as _up
_abh=np.r_[np.cumsum(np.linalg.norm(np.diff(_Xh[::-1],axis=0),axis=2),0)[::-1],np.zeros((1,_Xh.shape[1]))]
_vor=_Xh.copy()
for _it in range(6):
    for az_ in (45,-45):
        sg_=np.sign(az_); P_=np.vstack([_up(_Xh,6),_up(_Xv,6),_up(seam[None].repeat(2,0),4)]); P_=P_[P_[:,0]*sg_>0.05]; t_,h_,r_,o_=_um(P_*np.array([sg_,1,1]),45,lo=0.0,hi=0.24,n=240)
        sR=seam*np.array([sg_,1,1]); t0=(sR@r_).max(); z0=(sR@o_)[np.argmax(sR@r_)]; k_=(t_>=t0-0.001)&(t_<=t0+0.050)&(h_>-1); tt=np.r_[t0,t_[k_][1:]]; hh=np.r_[z0,h_[k_][1:]]
        H_=[(tt[0],hh[0])]                                   # obere Hülle
        for p_ in zip(tt[1:],hh[1:]):
            while len(H_)>1 and (H_[-1][1]-H_[-2][1])*(p_[0]-H_[-2][0])<=(p_[1]-H_[-2][1])*(H_[-1][0]-H_[-2][0]): H_.pop()
            H_.append(p_)
        H_=np.array(H_); zl_=np.interp(tt,H_[:,0],H_[:,1]); s_=np.clip((tt-t0)/0.045,0,1); L_=np.maximum(zl_-0.0045*4*s_*(1-s_)**2-hh,0); L_=np.convolve(np.pad(L_,3,mode='edge'),np.ones(7)/7,mode='valid')
        XR=_Xh*np.array([sg_,1,1]); a_=XR@r_; b_=XR[...,1]-XR[...,0]*1.0; q_=np.interp(a_,tt,L_,left=0,right=0)*ss(t0-0.012,t0,a_)
        q_=np.where(a_<t0,L_[1]*ss(t0-0.016,t0,a_),q_); z_=(XR@o_); hs_=np.interp(a_,tt,hh); w_=np.exp(-(np.maximum(hs_-z_-0.002,0)/0.012)**2)*ss(0.0,0.006,_abh)*(XR[...,0]>0.09)*(_abh<0.09)
        f_=gaussian_filter(q_*w_,(1.3,1.3)); f_[-1]=0; _Xh[...,2]+=f_*0.9
        if sg_>0: rx_=_Xh[-1,i1:,0]; rz_=_Xh[-1,i1:,2]; ry_=_Xh[-1,i1:,1]
        else: rx_=-_Xh[-1,:i0+1,0][::-1]; rz_=_Xh[-1,:i0+1,2][::-1]; ry_=_Xh[-1,:i0+1,1][::-1]
        x_=_Xh[...,0]*sg_; ob_=np.interp(x_,rx_,rz_)-0.16*np.maximum(_Xh[...,1]-np.interp(x_,rx_,ry_),0)-0.0004   # von vorn nie über der Schulterlinie
        e_=np.maximum(_Xh[...,2]-ob_,0)*(x_>=rx_[0])*(f_>1e-5); e_[-1]=0; _Xh[...,2]-=e_
        dd_,ii_=_KD(seam).query(_Xh); q3_=_Xh-seam[ii_]; bb_=(q3_*nor[ii_]).sum(-1); aa_=(q3_*_du[ii_]).sum(-1)   # nie über den Kragenansatz
        e_=np.maximum(bb_+0.0006+0.25*np.minimum(np.abs(aa_),0.02),0)*(1-ss(0.012,0.024,dd_))*(f_>1e-5)*(x_>0.05)*(_Xh[...,1]>0.022); e_[-1]=0; _Xh-=nor[ii_]*e_[...,None]
        if _it in (0,5): print('Mulde mm',az_,round(float(L_.max()*1e3),2))

# Fältchen aus dem Anheben glätten, Halsrand und Schulterlinie bleiben fest; anschließend liegt der Stoff wieder unter dem Kragenansatz
_w=gaussian_filter(np.linalg.norm(_Xh-_vor,axis=2),(2.5,2.5)); _w=np.clip(_w/0.0015,0,1); _w[-1]=0; _w[:,[0,-1]]=0; _w[0]=0
for _it in range(int(os.environ.get('TEE_GLATT','5'))): _Xh+=(0.25*(np.roll(_Xh,1,0)+np.roll(_Xh,-1,0)+np.roll(_Xh,1,1)+np.roll(_Xh,-1,1))-_Xh)*_w[...,None]
