# Waschung/Stoffbild als Flickenteppich (Image Quilting) aus freien Flächen des Fotos: behält Adern der Waschung, ohne sichtbare Wiederholung
import numpy as np, cv2
def quilt(proben,h,w,b=72,o=22,seed=1,n=60):
    r=np.random.default_rng(seed); st=b-o; H,W=h+b,w+b; out=np.zeros((H,W,3),np.float32); P=[]
    for p in proben:
        for f in (p,p[:,::-1],p[::-1]): P.append(np.ascontiguousarray(f.astype(np.float32)))
    P=[p for p in P if p.shape[0]>b and p.shape[1]>b]; ge=np.array([p.shape[0]*p.shape[1] for p in P],float); ge/=ge.sum()
    def naht(e):   # Weg kleinsten Fehlers von oben nach unten, True = neuer Flicken
        c=e.copy()
        for i in range(1,len(c)): q=np.pad(c[i-1],1,constant_values=1e9); c[i]+=np.minimum(np.minimum(q[:-2],q[1:-1]),q[2:])
        k=int(np.argmin(c[-1])); m=np.zeros(e.shape,np.float32)
        for i in range(len(c)-1,-1,-1):
            m[i,k:]=1
            if i: a=max(k-1,0); k=a+int(np.argmin(c[i-1,a:k+2]))
        return m
    for y in range(0,H-b+1,st):
        for x in range(0,W-b+1,st):
            K=[]; alt=out[y:y+b,x:x+b]
            for _ in range(n): p=P[r.choice(len(P),p=ge)]; i=r.integers(0,p.shape[0]-b); j=r.integers(0,p.shape[1]-b); K.append(p[i:i+b,j:j+b])
            K=np.stack(K); e=np.zeros(n); d=((K-alt)**2).sum(-1)
            if x: e+=d[:,:,:o].sum((1,2))
            if y: e+=d[:,:o].sum((1,2))
            q=K[int(np.argmin(e))]; m=np.ones((b,b),np.float32); d=((q-alt)**2).sum(-1)
            if x: m[:,:o]*=naht(d[:,:o])
            if y: m[:o]*=naht(d[:o].T).T
            m=np.minimum(cv2.GaussianBlur(m,(0,0),1.0),1)[...,None] if (x or y) else m[...,None]; out[y:y+b,x:x+b]=alt*(1-m)+q*m
    return out[:h,:w]
def hoch(I,s): h=I-cv2.GaussianBlur(I,(0,0),s); g=h.mean(-1,keepdims=True); q=np.abs(g)<0.6; k=(h*g*q).sum((0,1))/(g*g*q).sum(); return g*k+(h-g*k)*0.35   # Farbrauschen des JPEG dämpfen
