# Umriss Kragen-Schulter in Schrägansichten direkt aus den Punkten
import numpy as np
from scipy.ndimage import zoom,gaussian_filter1d
def ups(X,f=4): return np.stack([zoom(X[...,k],f,order=1) for k in range(3)],-1).reshape(-1,3)
def umriss(P,az,el=0.15,n=400,lo=None,hi=None):   # oberster Punkt je Bildspalte
    a=np.radians(az); r=np.array([np.cos(a),np.sin(a),0]); d=np.array([np.sin(a)*np.cos(el),-np.cos(a)*np.cos(el),np.sin(el)]); up=np.cross(d,r)*-1; up=up if up[2]>0 else -up
    x=P@r; z=P@up; b=np.linspace(lo,hi,n+1); k=np.digitize(x,b)-1; o=np.full(n,-9.); m=(k>=0)&(k<n); np.maximum.at(o,k[m],z[m]); return .5*(b[1:]+b[:-1]),o,r,up
