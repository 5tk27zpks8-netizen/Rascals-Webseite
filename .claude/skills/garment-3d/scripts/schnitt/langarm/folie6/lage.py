# Folie 6: beide Ansichten auf die Arbeitsfläche 1088x1024 legen. Das Rückenfoto ist kleiner (Breite 6 %, Höhe 3,5 %) und wird an die Vorderansicht angeglichen;
# über der Schulter wird es zusätzlich leicht gestreckt, damit die Kapuze in beiden Ansichten gleich hoch ist
import cv2,numpy as np
from scipy.interpolate import PchipInterpolator as PC
I=cv2.imread('../kfol/6_9.png'); bg=I[2,2]
YV=PC([-60,20.2,55,75,130,353,420],[-176,40.5,140,199,6.1+2.69*130,6.1+2.69*353,6.1+2.69*420])   # Fotozeile -> Zeile der Arbeitsfläche, hinten
if __name__=='__main__':
    yy,xx=np.mgrid[0:1024,0:1088].astype(np.float32); g=np.linspace(-60,420,20001); inv=np.interp(np.arange(1024),YV(g),g).astype(np.float32)
    for n,sx,cx in (('front',2.6,149.),('back',2.756,434.4)):
        J=I.copy(); 
        if n=='front': J[:,295:]=bg; my=(yy-35)/2.6
        else: J[:,:295]=bg; my=np.repeat(inv[:,None],1088,1)
        R=cv2.remap(J,(xx-544)/sx+cx,my.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=tuple(float(v) for v in bg)); cv2.imwrite('roh_'+n+'.png',R)
