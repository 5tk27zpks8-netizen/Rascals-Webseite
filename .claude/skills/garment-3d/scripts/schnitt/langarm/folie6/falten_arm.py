# Weiche Querfalten der Ärmelaußenseite (kein Foto von der Seite): gleiche Kurve für Form (form.py) und Helligkeit (textur.py). s = Meter unter der Bündchennaht (negativ = darüber)
import numpy as np
F={'L':((-.052,.0080,.80),(-.092,.0110,.62),(-.205,.0120,.55),(-.247,.0135,.85),(-.292,.0110,.45),(-.360,.0150,.30),(-.450,.0160,.34),(-.545,.0210,.34),(-.640,.0230,.28)),
   'R':((-.060,.0090,.75),(-.104,.0100,.50),(-.190,.0110,.45),(-.236,.0140,.90),(-.284,.0120,.55),(-.345,.0140,.30),(-.425,.0160,.34),(-.520,.0200,.36),(-.622,.0240,.28))}
def hoehe(s,sd,lf):   # lf 0 vorn .. 1 hinten: jede Falte läuft schräg und klingt an einem Ende früher aus
    o=0
    for k,(m,b,a) in enumerate(F[sd]):
        q=(-1)**k; c=m+q*0.030*(lf-.5)+0.006*np.sin(3.1*lf+k); w=np.exp(-((lf-(.5+q*.10))/.56)**4); o=o+a*w*(np.exp(-.5*((s-c)/b)**2)-.75*np.exp(-.5*((s-c-1.9*b)/(b*1.05))**2))
    return o
