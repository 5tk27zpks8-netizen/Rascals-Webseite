import json,struct,sys,numpy as np
def lade(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]; 
    print(f,j.get('extensionsUsed'))
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; ty={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'}[a['componentType']]; c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); s=v.get('byteStride') or np.dtype(ty).itemsize*c
        r=np.frombuffer(B,np.uint8,count=s*(a['count']-1)+np.dtype(ty).itemsize*c,offset=o); return np.lib.stride_tricks.as_strided(r,(a['count'],np.dtype(ty).itemsize*c),(s,1)).copy().view(ty).reshape(a['count'],c)
    for m in j['meshes']:
        if m['name']!='stoff': continue
        for p in m['primitives']:
            P=acc(p['attributes']['POSITION']); I=acc(p['indices'])[:,0]; q,ix=np.unique(P,axis=0,return_inverse=True); T=ix.ravel()[I].reshape(-1,3); T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
            E=np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); u,c=np.unique(E,axis=0,return_counts=True); print(m['name'],len(P),len(q),'Dreiecke',len(T),'Randkanten',(c==1).sum(),'mehrfach',(c>2).sum())
            r=u[c==1]; z=q[r].mean(1); s=(np.abs(z[:,2 if 0 else 1])>-9); print(np.histogram(z[:,1],8)); 
            n=np.cross(q[T[:,1]]-q[T[:,0]],q[T[:,2]]-q[T[:,0]]); print('kleinste Fläche mm2',np.sort(np.linalg.norm(n,axis=1)/2*1e6)[:5])
lade('tee.glb'); lade('deq.glb')
