# Marineblau von Folie 20: Farbgang Hell-Dunkel im Katalogfoto gemessen (Mittel je Helligkeitsstufe); Streifenfarben aus Bund und Kragen
import numpy as np
RGB=np.array([(0,0,0),(3.5,3.2,7),(7.8,6.9,14),(12,11.4,22),(16,15.8,30.3),(19.4,19.9,38.2),(22.4,23.5,44.5),(25.3,26.9,50.6),(28.1,29.8,56),(30.7,33.1,61.6),(33.5,36.6,67.1),(39.4,42.8,77.5),(47.2,53.2,93.4),(120,126,168),(255,255,255)],float); LU=RGB.mean(1)
def navy(g): return np.stack([np.interp(g,LU,RGB[:,k]) for k in range(3)],-1)
WEISS=np.array([229,229,232.]); ROT=np.array([210,3,29.])
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def streifen(C,d,m,g,schatten):   # Marine, Weiß, Rot vom Rand her: d Abstand zum Rand in m, m Maske, g (a,b,c) Grenzen, schatten Helligkeit relativ
    w=0.00035; W=(ss(g[0]-w,g[0]+w,d)*(1-ss(g[1]-w,g[1]+w,d))*m)[...,None]; R=(ss(g[1]-w,g[1]+w,d)*(1-ss(g[2]-w,g[2]+w,d))*m)[...,None]; lin=lambda c: (c/255.)**2.2; q=schatten[...,None]
    f=lambda c: 255*np.clip(lin(c)*q,0,1)**(1/2.2); return C*(1-W-R)+f(WEISS)*W+f(ROT)*R
