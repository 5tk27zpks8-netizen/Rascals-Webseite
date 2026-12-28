# Folie 22, Langarm-Sportshirt weiß: Kanten im Katalogbild (327x360) gemessen und eingerastet (vor.py -> kanten.npz), auf die Arbeitsfläche 1088x1024 gelegt.
_s,_tx,_ty=2.4,140.0,66.0; Zf=lambda P: np.atleast_2d(np.array(P,float))*_s+[_tx-.5,_ty-.5]
CP=328.; c=2*(CP/2*_s+_tx-.5)
_kn=np.load('kanten.npz'); _kq=lambda k,g=0,n=12: (lambda P: P[np.unique(np.r_[np.arange(0,len(P),n),len(P)-1])])(Zf(np.stack([(lambda x: np.r_[x[0],gaussian_filter1d(x,g,mode='nearest')[1:-1],x[-1]])(_kn[k][:,q]) if g else _kn[k][:,q] for q in (0,1)],1)))
F['AL'],F['AR']=Zf([(68.3,126)])[0],Zf([(258,125)])[0]
F['sideL']=np.vstack([_kq('sideL',9),Zf([(67.9,152),(68.1,144),(68.3,135)]),[F['AL']]]); F['sideR']=np.vstack([_kq('sideR',9),Zf([(259.2,150),(258.7,142),(258.3,133)]),[F['AR']]])
F['hem']=_kq('hem',3); F['hem'][[0,-1]]=F['sideL'][0],F['sideR'][0]
F['armL']=np.vstack([[F['AL']],Zf([(64.8,116),(61.4,106),(58.7,97),(56.5,87),(54.6,75),(52.9,62),(51,50),(48.5,39.7)])])
F['armR']=np.vstack([[F['AR']],Zf([(262,115),(265.2,106),(267.8,97),(270,87),(271.9,75),(273.7,62),(275.8,50),(278.5,39.3)])])
F['SL'],F['SR']=F['armL'][-1],F['armR'][-1]
F['cufL']=Zf([(5.3,347.6),(12,344.2),(20,341.6),(30,340.6),(39.9,341)]); F['cufR']=Zf([(318.6,347.8),(309,344.2),(300,341.6),(292,340.9),(284,341.8)])
F['inL']=np.vstack([[F['AL']],Zf([(68.2,135),(67.9,144),(67.7,152)]),_kq('inL',8)]); F['inR']=np.vstack([[F['AR']],Zf([(258.4,133),(259,142),(259.5,150)]),_kq('inR',8)])
F['outL']=_kq('outL',8); F['outR']=_kq('outR',8)
for _q,_e in (('L',-1),('R',-1)): F['in'+_q][_e]=F['cuf'+_q][-1]; F['out'+_q][_e]=F['cuf'+_q][0]
F['NL'],F['NR']=Zf([(111.3,8.8)])[0],Zf([(216.7,8.8)])[0]; NY=float(F['NL'][1])
F['shL']=np.vstack([_kq('shL',4)[:-1],[F['NL']]]); F['shR']=np.vstack([[F['NR']],_kq('shR',4)[1:]]); F['shL'][0]=F['SL']; F['shR'][-1]=F['SR']
F['neck']=np.vstack([[F['NL']],Zf([(111.9,13),(113.4,19.5),(116.3,26.6),(120.5,32.6),(126,37.2),(133,40.8),(141,43.3),(150,44.9),(160,45.5),(170,45.2),(180,43.8),(190,41),(198,37.2),(204.6,32.4),(209.6,26.8),(213.4,19.8),(215.6,13)]),[F['NR']]])
F['topf']=Zf([(124.5,1.2),(122.3,3.5),(121.7,8),(123,13.5),(126,19.5),(130,24.7),(135,29),(141,32.2),(149,34.5),(158,35.4),(167,35.3),(176,34.2),(185,31.8),(192.5,28),(199,22.5),(203.5,16),(206.2,10),(206.6,5),(205.2,2),(203,1.1)])
TA=(224,305); TY=(445,487); TN=(130,240)
for k in ('hem','neck'): B[k]=mir(F[k],c)[::-1]
for k in ('side','arm','cuf','out','in'): B[k+'L'],B[k+'R']=mir(F[k+'R'],c),mir(F[k+'L'],c)
B['AL'],B['AR']=mir([F['AR']],c)[0],mir([F['AL']],c)[0]; B['NL'],B['NR']=mir([F['NR']],c)[0],mir([F['NL']],c)[0]; B['shL'],B['shR']=mir(F['shR'],c)[::-1],mir(F['shL'],c)[::-1]
_n0,_n1=B['NL'][0],B['NR'][0]; _h=lambda t,y: (_n0+(_n1-_n0)*t,NY+y)
B['neck']=np.array([B['NL'],_h(.055,1.6),_h(.16,5.0),_h(.328,9.0),_h(.5,10.6),_h(.672,9.0),_h(.84,5.0),_h(.945,1.6),B['NR']])   # Naht hinten: im Halsausschnitt sichtbar
B['topb']=mir(Zf([(124.5,1.2),(130,1.3),(135,1.8),(145,2.7),(155,3.4),(165,3.6),(175,3.2),(185,2.2),(195,1.2),(203,1.1)]),c)[::-1]
# Saum ausgestellt wie im Foto (Perspektive des Betrachters nimmt unten rund 4 % weg)
def _weit(P): P=np.array(P,float); t_=np.clip((P[:,1]-(235*_s+_ty))/(118*_s),0,1); t_=t_*t_*(3-2*t_); P[:,0]=c/2+(P[:,0]-c/2)*(1+.040*t_); return P
for _T in (F,B):
    for k in ('hem','sideL','sideR'): _T[k]=_weit(_T[k])
# Raglannähte: Kragen -> Achsel
RAG=dict(L=Zf([(114.5,23),(104,34.5),(96,41),(88,46.5),(80,53.5),(74,61),(69,69.5),(65,79),(63,89),(62.3,98),(63.5,108),(66,117),(68.3,126)]),R=Zf([(212,23),(222,35),(231,42.5),(240,48.5),(247,54.5),(253,61.5),(257,69.5),(260,78),(262.3,88),(263,98),(262,108),(260,117),(258,125)]))
