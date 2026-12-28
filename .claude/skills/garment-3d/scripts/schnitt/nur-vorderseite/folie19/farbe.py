# Marineblau dieses Polos: Farbgang Hell-Dunkel im Katalogfoto gemessen (Mittel je Helligkeitsstufe); Streifenfarben aus Bund und Kragen
import numpy as np
RGB=np.array([(0,0,0),(1.6,2.4,6.4),(7,8.6,16),(13.6,15.2,25.8),(17,19.1,31.7),(21,24.1,38.4),(25.2,28.2,44.8),(28.8,31.8,48.9),(31.9,34.9,52.2),(35,37.9,55.9),(40.1,42.8,61.4),(46.6,49.1,68.1),(120,124,148),(255,255,255)],float); LU=RGB.mean(1)
def navy(g): return np.stack([np.interp(g,LU,RGB[:,k]) for k in range(3)],-1)
WEISS=np.array([229,229,232.]); ROT=np.array([186,3,30.])
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def streifen(C,d,m,g,schatten):   # Marine, Weiß, Rot vom Rand her: d Abstand zum Rand in m, m Maske, g (a,b,c) Grenzen, schatten Helligkeit relativ
    w=0.00035; W=(ss(g[0]-w,g[0]+w,d)*(1-ss(g[1]-w,g[1]+w,d))*m)[...,None]; R=(ss(g[1]-w,g[1]+w,d)*(1-ss(g[2]-w,g[2]+w,d))*m)[...,None]; lin=lambda c: (c/255.)**2.2; q=schatten[...,None]
    f=lambda c: 255*np.clip(lin(c)*q,0,1)**(1/2.2); return C*(1-W-R)+f(WEISS)*W+f(ROT)*R
