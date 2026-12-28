# Folie 25, Muskelshirt weiß: Kanten im Katalogbild (199x356) gemessen und eingerastet (vor.py -> kanten.npz), auf die Arbeitsfläche 1088x1024 gelegt.
_s,_tx,_ty=2.4,292.0,66.0; Zf=lambda P: np.atleast_2d(np.array(P,float))*_s+[_tx-.5,_ty-.5]
CP=200.2; c=2*(CP/2*_s+_tx-.5)
_kn=np.load('kanten.npz'); _kq=lambda k,g=0,n=12: (lambda P: P[np.unique(np.r_[np.arange(0,len(P),n),len(P)-1])])(Zf(np.stack([(lambda x: np.r_[x[0],gaussian_filter1d(x,g,mode='nearest')[1:-1],x[-1]])(_kn[k][:,q]) if g else _kn[k][:,q] for q in (0,1)],1)))
TA=(240,335); TY=(-2,-1); TN=(150,290)
F['sideL'],F['sideR']=_kq('sideL',5.5,8)[::-1],_kq('sideR',5.5,8)[::-1]
F['armL'],F['armR']=_kq('armL',9)[::-1],_kq('armR',9)[::-1]
_ya=122.5*_s+_ty   # tiefster Punkt des Armlochs: Einzug im Umriss; darunter läuft nur noch die Blende um die Seite
for _q in 'LR':
    _a,_b=F['arm'+_q],F['side'+_q]; F['side'+_q]=np.vstack([_b[:-1],_a[_a[:,1]>_ya][:]][:2]); F['arm'+_q]=_a[_a[:,1]<=_ya]; _sg=1 if _q=='L' else -1; F['side'+_q]=np.vstack([F['side'+_q],F['arm'+_q][:1]]); _y=(F['side'+_q][:,1]-_ty)/_s; F['side'+_q][:,0]+=_sg*1.0*_s*np.exp(-((_y-130.5)/5.)**2)
F['hem']=_kq('hem',3); F['hem'][[0,-1]]=F['sideL'][0],F['sideR'][0]
F['NL'],F['NR']=Zf([(49.6,4.6)])[0],Zf([(150.6,4.6)])[0]; NY=float(F['NL'][1])
_sl,_sr=_kq('shL',4),_kq('shR',4); F['shL']=np.vstack([_sl[_sl[:,0]<F['NL'][0]-8],[F['NL']]]); F['shR']=np.vstack([[F['NR']],_sr[_sr[:,0]>F['NR'][0]+8]])
F['shL'][0]=F['armL'][-1]; F['shR'][-1]=F['armR'][-1]; F['AL'],F['AR']=F['armL'][0],F['armR'][0]
F['neck']=np.vstack([[F['NL']],Zf([(50.6,10),(52.8,16.5),(56.6,23.5),(61.6,30),(68,35.8),(75.6,40.4),(83.6,43.4),(92,45.1),(100.6,45.6),(109,45.1),(117.2,43.3),(125,40.2),(132.4,35.6),(138.8,29.8),(143.8,23.2),(147.4,16.2),(149.7,10)]),[F['NR']]])
F['topf']=Zf([(57,.7),(57.2,4),(58.4,10),(60.8,16.5),(64.6,22.6),(69.8,28),(76.4,32.3),(84,35.3),(92,36.9),(100.2,37.3),(108.4,36.7),(116.6,34.7),(124.2,31.6),(130.8,27.4),(135.8,22),(139.5,16),(142,9.6),(143,4),(143.2,.6)])
for k in ('hem','neck'): B[k]=mir(F[k],c)[::-1]
for k in ('side','arm'): B[k+'L'],B[k+'R']=mir(F[k+'R'],c),mir(F[k+'L'],c)
B['NL'],B['NR'],B['AR']=mir([F['NR']],c)[0],mir([F['NL']],c)[0],B['armR'][0]; B['shL'],B['shR']=mir(F['shR'],c)[::-1],mir(F['shL'],c)[::-1]
_n0,_n1=B['NL'][0],B['NR'][0]; _h=lambda t,y: (_n0+(_n1-_n0)*t,NY+y*_s)
B['neck']=np.array([B['NL'],_h(.05,1.9),_h(.14,5.1),_h(.25,8.4),_h(.37,11.0),_h(.5,12.0),_h(.63,11.0),_h(.75,8.4),_h(.86,5.1),_h(.95,1.9),B['NR']])   # Naht hinten: im Halsausschnitt sichtbar
B['topb']=mir(Zf([(57,.7),(62,2.6),(70,5.4),(80,7.6),(90,8.7),(100,9),(110,8.7),(120,7.6),(130,5.1),(138,2.2),(143.2,.6)]),c)[::-1]
def _weit(P): P=np.array(P,float); t_=np.clip((P[:,1]-(215*_s+_ty))/(130*_s),0,1); t_=t_*t_*(3-2*t_); P[:,0]=c/2+(P[:,0]-c/2)*(1+.035*t_); return P   # Perspektive des Betrachters nimmt unten Breite weg
for _T in (F,B):
    for k in ('hem','sideL','sideR'): _T[k]=_weit(_T[k])
