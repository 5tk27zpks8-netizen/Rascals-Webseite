# Folie 18: das Logo ist im Foto nur 76 Pixel breit. Lage, Linien und Farben sind am 19,2-fach vergrößerten Foto abgenommen, die Buchstaben kommen aus der Vereinsschrift (Motiv text-rascals-weiss)
import cv2,numpy as np
from scipy.interpolate import PchipInterpolator as PC
W,H=1459,1190; SS=2; C=np.zeros((H*SS,W*SS,3),np.float32); A=np.zeros((H*SS,W*SS),np.float32)
def auf(m,col): global C,A; m=cv2.GaussianBlur(m.astype(np.float32)/255.,(0,0),1.6); C=np.where((m>0.02)[...,None],C*(1-m[...,None])+np.array(col[::-1],np.float32)*m[...,None],C) if A.max()>0 else np.full_like(C,1)*np.array(col[::-1],np.float32); A=np.maximum(A,m)
def weich(P,n=300):
    P=np.array(P,float); l=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; return PC(l,P)(np.linspace(0,l[-1],n))
def linie(P,b,col,rund=True):
    m=np.zeros((H*SS,W*SS),np.uint8); Q=weich(P) if rund else np.array(P,float); cv2.polylines(m,[np.round(Q*SS*8).astype(np.int32)],False,255,int(b*SS),cv2.LINE_AA,3); auf(m,col)
def feld(P,col,rund=False): m=np.zeros((H*SS,W*SS),np.uint8); Q=weich(P) if rund else np.array(P,float); cv2.fillPoly(m,[np.round(Q*SS*8).astype(np.int32)],255,cv2.LINE_AA,3); auf(m,col)
LI=(206,211,228); WE=(240,242,250); RO=(205,20,27); RD=(160,22,30)
feld([(190,398),(225,350),(290,285),(380,222),(480,172),(590,142),(700,130),(800,133),(893,150),(800,262),(680,380),(580,470),(488,540),(468,480),(446,408),(405,378),(350,402),(270,418)],RO)
feld([(190,398),(235,345),(300,335),(350,350),(400,376),(350,402),(270,418)],RD)
linie([(425,424),(370,440),(300,460),(228,462),(170,442),(146,414),(170,365),(240,282),(335,205),(450,142),(570,102),(700,86),(820,92),(906,118)],21,LI)
linie([(425,424),(427,546),(206,549),(262,622),(318,690)],20,LI,False); linie([(272,708),(322,690)],20,LI,False)
linie([(906,120),(970,62),(986,120),(1026,214),(1130,130),(1122,250),(1102,372)],19,LI,False)
linie([(322,688),(600,690),(832,686)],12,(120,130,152)); linie([(832,684),(872,708)],16,LI,False)
linie([(1058,378),(980,370),(890,378),(826,404),(803,440),(816,510),(846,585),(884,655),(935,697),(1060,700),(1190,700),(1236,676),(1252,600),(1256,500),(1246,410),(1222,374),(1170,368),(1100,376)],23,WE)
linie([(600,640),(700,580),(830,512),(980,455),(1110,424),(1220,424)],19,LI); linie([(620,646),(760,618),(850,590),(980,548),(1120,520),(1240,518)],19,LI)
feld([(545,648),(640,600),(716,566),(672,612),(650,640),(600,656)],WE)
linie([(1116,424),(1130,560),(1152,698)],18,LI); linie([(1214,424),(1222,560),(1206,690)],16,LI); linie([(1168,440),(1176,560),(1180,676)],9,(150,158,180)); linie([(1028,592),(1068,596),(1090,622),(1100,656)],17,WE); linie([(1252,384),(1272,520),(1286,676)],12,(150,158,180))
S=cv2.imread('text-rascals-weiss.webp',-1); s=S[...,3]; n,l,st,_=cv2.connectedComponentsWithStats((s>127).astype(np.uint8)); T=sorted([tuple(q[:5]) for q in st[1:] if q[4]>300]); print(len(T),T)
if len(T)!=7:   # Buchstaben berühren sich: an den dünnsten Spalten trennen
    d=(s>127).sum(0).astype(float); w=s.shape[1]; cut=[0]; 
    for k in range(1,7): e=int(w*k/7); r=slice(e-int(w*.05),e+int(w*.05)); cut.append(r.start+int(np.argmin(cv2.GaussianBlur(d[None].astype(np.float32),(0,0),1.2)[0][r])))
    cut.append(w); print(cut); T=[(a,0,b-a,s.shape[0],0) for a,b in zip(cut[:-1],cut[1:])]
B=[(52,690,232,1010),(254,732,446,1008),(470,735,624,1010),(654,735,808,1010),(824,732,1008,1008),(1036,735,1198,1008),(1214,708,1388,1026)]
for t,b in zip(T,B):
    g=s[t[1]:t[1]+t[3],t[0]:t[0]+t[2]]; xs=np.where(g.max(0)>127)[0]; ys=np.where(g.max(1)>127)[0]; g=g[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]; m=np.zeros((H*SS,W*SS),np.uint8); q=cv2.resize(g,((b[2]-b[0])*SS,(b[3]-b[1])*SS),interpolation=cv2.INTER_CUBIC if g.shape[0]<(b[3]-b[1])*SS else cv2.INTER_AREA); m[b[1]*SS:b[3]*SS,b[0]*SS:b[2]*SS]=q; auf(m,WE)
GL={'H':[[(0,0),(0,1)],[(1,0),(1,1)],[(0,.5),(1,.5)]],'E':[[(1,0),(0,0),(0,1),(1,1)],[(0,.5),(.85,.5)]],'L':[[(0,0),(0,1),(1,1)]],'N':[[(0,1),(0,0),(1,1),(1,0)]],'S':[[(1,.12),(.8,0),(.2,0),(0,.15),(0,.38),(.2,.5),(.8,.5),(1,.62),(1,.85),(.8,1),(.2,1),(0,.88)]],'T':[[(0,0),(1,0)],[(.5,0),(.5,1)]],'I':[[(.5,0),(.5,1)]]}
wort='HELLENSTEIN'; x0,x1,y0,y1=300,1108,1058,1114; st_=(x1-x0-40)/(len(wort)-1)
for k,ch in enumerate(wort):
    for P in GL[ch]: linie([(x0+k*st_+p[0]*40,y0+p[1]*(y1-y0)) for p in P],11,(176,182,200),False)
o=np.dstack([C,A*255]); o=cv2.resize(o,(W,H),interpolation=cv2.INTER_AREA); cv2.imwrite('decal_front.png',o.clip(0,255).astype(np.uint8))
a=o[...,3:]/255; v=o[...,:3]*a+np.array([45,26,21])*(1-a); u=cv2.resize(cv2.imread('logo_roh.png'),(W,H),interpolation=3); cv2.imwrite('w.png',np.hstack([u,v]).clip(0,255).astype(np.uint8))
kl=cv2.resize(v,(76,62),interpolation=cv2.INTER_AREA); print('Abweichung zum Foto (Mittel)',np.abs(kl-cv2.resize(u,(76,62),interpolation=cv2.INTER_AREA)).mean().round(1))
# Randpixel: Farbe der nächsten deckenden Stelle, damit beim Verkleinern kein Rot in die weißen Linien läuft
from scipy.ndimage import distance_transform_edt as edt
D=cv2.imread('decal_front.png',-1).astype(np.float32); al=D[...,3]; c=D[...,:3]; ix=edt(al<=235,return_distances=False,return_indices=True); c=c[ix[0],ix[1]]; r=(c[...,2]-c[...,1]>70); c=np.where(r[...,None],c,np.array([242,234,232.])); cv2.imwrite('decal_front.png',np.dstack([c,al]).astype(np.uint8))
