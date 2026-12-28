import numpy as np,cv2
from sil import ups
from scipy.ndimage import gaussian_filter1d as g
F=np.load('form.npz'); v,h=ups(F['rumpf_v_X'],4),ups(F['rumpf_h_X'],4); zb=np.arange(-0.24,0.12,0.002)
def si(P,az,sg,el=.15):
    a=np.radians(az); r=np.array([np.cos(a),np.sin(a),0]); d=np.array([np.sin(a)*np.cos(el),-np.cos(a)*np.cos(el),np.sin(el)]); up=np.array([0,0,1.])-d*np.sin(el); up/=np.linalg.norm(up); x=P@r*sg; z=P@up; k=np.digitize(z,zb)-1; o=np.full(len(zb),-9.); m=(k>=0)&(k<len(zb)); np.maximum.at(o,k[m],x[m]); return o
img=np.full((1000,2000,3),255,np.uint8); j=0
for az in (45,-45,135,-135):
    for sg in (-1,1):
        A,B=si(v,az,sg),si(h,az,sg)
        for c,o in ((( 0,0,255),A),((255,0,0),B)):
            for x,z in zip(o,zb): cv2.circle(img,(int(j*240+ (x-0.17)*2400+20),int(950-(z+.24)*2500)),2,c,-1)
        M=np.maximum(A,B); d2=np.gradient(np.gradient(g(M,2),.002),.002); i=np.argsort(-np.abs(d2[8:-8]))[:1]+8; print(az,sg,'Knick bei z',zb[i].round(3),'Krümmung',d2[i].round(1),'vorn' if A[i[0]]>B[i[0]] else 'hinten'); j+=1
for k,(X,c) in enumerate(((F['rumpf_v_X'],0),(F['rumpf_v_X'],-1),(F['rumpf_h_X'],0),(F['rumpf_h_X'],-1))): e=X[:,c]; print('Kante',k,[(round(float(z),3),round(float(abs(x)),4)) for x,z in e[::6][:,[0,2]] if -.24<z<.12])
cv2.imwrite('p3.png',img)
