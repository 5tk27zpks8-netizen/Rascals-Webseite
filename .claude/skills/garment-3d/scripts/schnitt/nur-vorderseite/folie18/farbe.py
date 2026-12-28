# Marineblau: Farbgang Hell-Dunkel im Katalogfoto gemessen (Mittel je Helligkeitsstufe)
import numpy as np
RGB=np.array([(0,0,0),(1.4,2.2,6.8),(6,8,19),(11,14,27),(16,19,35),(21,24,42),(26,30,50),(32,37,60),(120,128,160),(255,255,255)],float); LU=RGB.mean(1)
def navy(g): return np.stack([np.interp(g,LU,RGB[:,k]) for k in range(3)],-1)
