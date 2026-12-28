import numpy as np,cv2,sys
F=np.load('form.npz'); K,X0,Y0=870.,533.,518.
im=np.full((1500,2000,3),255,np.uint8)
from scipy.interpolate import griddata
for n,yp in enumerate((160,190,210,225,245,280,320,360)):   # Foto-y -> Höhe
    yc=1.48*yp+62.5; ox,oy=(n%4)*500,(n//4)*750
    cv2.putText(im,f'Foto y={yp}',(ox+10,oy+30),0,.8,0,2)
    for k,c in (('rumpf_v',(0,0,255)),('arm_vR',(255,0,0)),('rumpf_h',(150,150,255)),('arm_hR',(255,170,150))):
        P=F[k+'_P'] if k.endswith('vR') or k=='rumpf_v' else F[k+'_P']; X=F[k+'_X']
        for j in range(P.shape[1]):
            i=np.argsort(P[:,j,1]); a=P[i,j,1]
            if a[0]<=yc<=a[-1]:
                x=np.interp(yc,a,X[i,j,0]); y=np.interp(yc,a,X[i,j,1]); q=(int(ox+(x-.15)*1250),int(oy+400+y*1500))
                if ox<=q[0]<ox+500: cv2.circle(im,q,3,c,-1)
    cv2.line(im,(int(ox+((800-X0)/K-.15)*1250),oy+60),(int(ox+((800-X0)/K-.15)*1250),oy+700),(0,180,0),1)
cv2.imwrite('p2.png',im)

v=F['rumpf_v_X']; kr=F['kragen']; nf=int(F['nf']); im=np.full((900,900,3),255,np.uint8); mi=(int(F['i0'])+int(F['i1']))//2; p=lambda y,z:(int(450+(y+.085)*9000),int(300-(z-.43)*9000))
for q in v[-60:,mi]: cv2.circle(im,p(q[1],q[2]),4,(0,0,255),-1)
for q in kr[nf//2]: cv2.circle(im,p(q[1],q[2]),4,(255,0,0),-1)
cv2.imwrite('p4.png',im)
