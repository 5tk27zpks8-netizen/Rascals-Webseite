# Oversize: TRELLIS-Form übernehmen, Seitenverhältnis auf den Katalog bringen (B/H 0,85 statt 0,96), neu exportieren (Normalen über verschweißte Positionen gemittelt)
import bpy, bmesh, os
from mathutils import Vector, Matrix
D=os.environ.get('GARMENT_WORK','./work').rstrip('/')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=D+'sweater_orig.glb')
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
SX,SZ=float(os.environ.get('OV_SX','0.968')),float(os.environ.get('OV_SZ','1.074'))
ob.data.transform(ob.matrix_world.inverted()@Matrix.Diagonal((SX,1.0,SZ,1.0))@ob.matrix_world)
bm=bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
# Delle hinten unten links (TRELLIS-Fehler, im Katalog glatt): Punkte in der Ellipse als Membran glätten, Rand fest
import numpy as np
bm.verts.ensure_lookup_table()
W=ob.matrix_world; key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5))
grp={}; [grp.setdefault(key(v),[]).append(v) for v in bm.verts]
G=list(grp.values()); gi={id(v):k for k,g in enumerate(G) for v in g}
Pw=np.array([(W@g[0].co)[:] for g in G])
nb=[set() for _ in G]
for e in bm.edges:
    a,b=gi[id(e.verts[0])],gi[id(e.verts[1])]
    if a!=b: nb[a].add(b); nb[b].add(a)
CX,CZ,RX,RZ=[float(x) for x in os.environ.get('OV_DENT','0.27,-0.22,0.09,0.12').split(',')]
r=((Pw[:,0]-CX)/RX)**2+((Pw[:,2]-CZ)/RZ)**2
reg=np.where((r<1)&(Pw[:,1]>-0.10))[0]; w=np.clip((1-r[reg])/0.35,0,1)   # weicher Rand
nbl=[np.array(sorted(nb[k])) for k in reg]
for it in range(int(os.environ.get('OV_DENT_IT','0'))):
    avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(reg,nbl)])
    Pw[reg]+=(avg-Pw[reg])*(0.5*w)[:,None]
Wi=W.inverted()
for k in reg:
    co=Wi@__import__('mathutils').Vector(Pw[k])
    for v in G[k]: v.co=co
print('Delle geglättet, Punkte',len(reg))
# Taubin-Glättung über verschweißte Gruppen: schließt flache Spalten/Kerben (Schulternaht), erhält Volumen
# Kerben/Schlitze zwischen Ärmel und Rumpf (TRELLIS): je Ellipsoid Membran-Glättung, Rand fest -> Fläche spannt über die Kerbe
for spec in os.environ.get('OV_SLOTS','').split(';'):
    if not spec: continue
    cx,cy,cz,rx,ry,rz=[float(x) for x in spec.split(',')]
    r=((Pw[:,0]-cx)/rx)**2+((Pw[:,1]-cy)/ry)**2+((Pw[:,2]-cz)/rz)**2
    reg=np.where(r<1)[0]; w=np.clip((1-r[reg])/0.2,0,1); nbl=[np.array(sorted(nb[k])) for k in reg]
    for it in range(int(os.environ.get('OV_SLOT_IT','400'))):
        avg=np.array([Pw[n].mean(0) for n in nbl]); Pw[reg]+=(avg-Pw[reg])*(0.6*w)[:,None]
    print('Schlitz geschlossen',spec,'Punkte',len(reg))
# Spalten füllen: Referenz = stark Taubin-geglättete Fläche; Punkte, die tiefer als OV_GAP (m) nach innen liegen, auf die Referenz
GI=int(os.environ.get('OV_GAP_IT','0')); GAP=float(os.environ.get('OV_GAP','0.010'))
if GI:
    allk=np.arange(len(G)); nba=[np.array(sorted(x)) for x in nb]
    Q=Pw.copy()
    for it in range(GI):
        for lam in (0.5,-0.53):
            Q+=lam*(np.array([Q[n].mean(0) if len(n) else Q[k] for k,n in zip(allk,nba)])-Q)
    # Normale der Referenz über Nachbarschaft (nach außen: weg vom Schwerpunkt des Teils in x/y)
    c=Q.mean(0); out=Q-c; out[:,2]*=0.3; out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9
    dep=np.einsum('ij,ij->i',Q-Pw,out)          # >0: Punkt liegt innen
    m=dep>GAP
    # weich: Nachbarn der Spaltpunkte teilweise mitnehmen
    wgt=m.astype(float)
    for _ in range(3): wgt=np.maximum(wgt,np.array([wgt[n].mean()*0.8 if len(n) else 0 for n in nba]))
    Pw=Pw+(Q-Pw)*wgt[:,None]
    print('Spalten gefüllt: Punkte',int(m.sum()),'weich',int((wgt>0.05).sum()))
TI=int(os.environ.get('OV_TAUBIN','30'))
if TI:
    allk=np.arange(len(G)); nba=[np.array(sorted(x)) for x in nb]
    deg=np.array([len(x) for x in nba]); ok=deg>0
    for it in range(TI):
        for lam in (0.5,-0.53):
            avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(allk,nba)])
            Pw+=lam*(avg-Pw)
    # Ärmel und Flanken zusätzlich glätten: TRELLIS-Knitter erzeugen dort satinartige Streiflichter
    SI=int(os.environ.get('OV_SLEEVE_IT','40'))
    if SI:
        ax=np.abs(Pw[:,0]); ws=np.clip((ax-0.20)/0.08,0,1); ws=ws*ws*(3-2*ws)
        for it in range(SI):
            for lam in (0.5,-0.53):
                avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(allk,nba)])
                Pw+=lam*ws[:,None]*(avg-Pw)
        print('Ärmel/Flanken geglättet',SI,'Punkte',int((ws>0.5).sum()))
    # Runde 11: scharfe Faltengrate am Rumpf entschärfen (dünne Glanzlinien beim Drehen)
    RG=int(os.environ.get('OV_RIDGE_IT','0'))
    if RG:
        zt_=Pw[:,2].max(); bodym=(np.abs(Pw[:,0])<0.27)&(Pw[:,2]<zt_-0.10)
        for it in range(RG):
            avg=np.array([Pw[n].mean(0) if len(n) else Pw[k] for k,n in zip(allk,nba)])
            lap=np.linalg.norm(avg-Pw,axis=1); thr=np.percentile(lap[bodym],float(os.environ.get('OV_RIDGE_PCT','85')))
            wr=np.clip((lap-thr)/max(thr,1e-6),0,1)*bodym
            Pw+=0.5*wr[:,None]*(avg-Pw)
        print('Faltengrate geglättet',RG)
    # Kragen flacher: Bereich oberhalb der Schulterlinie in der Höhe stauchen (Katalog: flacher Rundhals)
    CK=float(os.environ.get('OV_COLLAR_K','0.65'))
    if CK<1:
        zmx,zmn=Pw[:,2].max(),Pw[:,2].min(); Hh=zmx-zmn; zc=zmx-float(os.environ.get('OV_COLLAR_ZONE','0.04'))*Hh
        wx=np.clip((0.14*Hh/1.08-np.abs(Pw[:,0]))/(0.03*Hh/1.08),0,1)
        up=np.clip(Pw[:,2]-zc,0,None); Pw[:,2]-=wx*up*(1-CK)
        print('Kragen gestaucht',CK,'Punkte',int(((up>0)&(wx>0)).sum()))
    # Runde 6: Ärmel fallen lassen (Drehung um den Schulterpunkt), Saumecken flach, Rundhals nach außen geneigt
    TH=float(os.environ.get('OV_DROOP','0'))
    if TH:
        import math
        X0,X1=float(os.environ.get('OV_DROOP_X0','0.235')),float(os.environ.get('OV_DROOP_X1','0.30'))
        PZ=float(os.environ.get('OV_DROOP_PZ','0.40'))
        ax=np.abs(Pw[:,0]); w=np.clip((ax-X0)/(X1-X0),0,1); w=w*w*(3-2*w)
        for sg in (1,-1):
            m=(np.sign(Pw[:,0])==sg)&(w>0)
            a=np.radians(TH)*w[m]; px=sg*X0
            dx=Pw[m,0]-px; dz=Pw[m,2]-PZ
            c,s_=np.cos(a),np.sin(a)
            # nach unten drehen: rechts (sg=1) im Uhrzeigersinn in der x-z-Ebene
            Pw[m,0]=px+dx*c+sg*dz*s_
            Pw[m,2]=PZ-sg*dx*s_+dz*c
        print('Ärmel gesenkt',TH,'Grad, Punkte',int((w>0).sum()))
    HC=float(os.environ.get('OV_HEMFLAT','0'))
    if HC:
        from scipy.ndimage import gaussian_filter1d
        zmn=Pw[:,2].min(); bins=np.linspace(-0.30,0.30,61); zb=np.full(len(bins),np.nan)
        body=(np.abs(Pw[:,0])<0.285)&(Pw[:,2]<Pw[:,2].min()+0.12)
        for i,b in enumerate(bins):
            mm=body&(np.abs(Pw[:,0]-b)<0.006)
            if mm.sum(): zb[i]=Pw[mm,2].min()
        ok=~np.isnan(zb); zb=np.interp(bins,bins[ok],zb[ok]); zc0=np.median(zb[np.abs(bins)<0.15])
        d=np.clip(zb-zc0,0,0.06)*HC
        dv=np.interp(Pw[:,0],bins,d); zbv=np.interp(Pw[:,0],bins,zb)
        f=np.clip(1-(Pw[:,2]-zbv)/0.12,0,1)*body
        Pw[:,2]-=dv*f
        print('Saumecken abgesenkt, max',round(float(d.max()),4))
    HE=float(os.environ.get('OV_HEMEDGE','0.04'))
    if HE:
        # Saumzone (geschlossenes Netz): z nur innerhalb der Zone glätten -> Wellen der Unterkante laufen aus, Kante bleibt unten
        zmn=Pw[:,2].min(); band=np.where((Pw[:,2]<zmn+HE)&(np.abs(Pw[:,0])<0.30))[0]
        inb=np.zeros(len(Pw),bool); inb[band]=True
        nbb=[np.array([n for n in nb[k] if inb[n]]) for k in band]
        w=np.clip(1-(Pw[band,2]-zmn)/HE,0,1); w=w*w*(3-2*w)
        z=Pw[band,2].copy(); z0=z.copy(); pos={k:i for i,k in enumerate(band)}
        nbi=[np.array([pos[n] for n in a]) for a in nbb]
        for it in range(int(os.environ.get('OV_HEMEDGE_IT','80'))):
            z=np.array([0.5*z[i]+0.5*z[a].mean() if len(a) else z[i] for i,a in enumerate(nbi)])
        Pw[band,2]=z0+(z-z0)*w
        print('Saumzone geglättet, Punkte',len(band),'max',round(float(np.abs(z-z0).max()),4))
    CT=float(os.environ.get('OV_COLLAR_TILT','0.45'))
    if CT:
        zmx=Pw[:,2].max(); Hh=zmx-Pw[:,2].min(); zc=zmx-0.06*Hh
        wx=np.clip((0.15*Hh/1.08-np.abs(Pw[:,0]))/(0.03*Hh/1.08),0,1)
        up=np.clip(Pw[:,2]-zc,0,None)*wx
        cxy=np.array([0.0,np.median(Pw[up>0,1]) if (up>0).any() else 0.0])
        r=Pw[:,:2]-cxy; rn=np.linalg.norm(r,axis=1,keepdims=True)+1e-9
        Pw[:,:2]+=r/rn*(CT*up)[:,None]
        print('Rundhals geneigt',CT,'Punkte',int((up>0).sum()))
    # Runde 7: Profil flacher (Tiefe/Breite ~0,6) und Vorderteil unter der Brust senkrecht statt keilförmig
    SK=float(os.environ.get('OV_SLEEVE_K','0.82'))
    if SK!=1:
        XB=float(os.environ.get('OV_SLEEVE_XB','0.27'))
        ax=np.abs(Pw[:,0]); e=np.clip(ax-XB,0,None)
        # weicher Übergang: Abstand außerhalb XB wird mit SK gestaucht (Ableitung stetig über 0,03 m)
        t=np.clip(e/0.03,0,1); k=1+(SK-1)*t*t*(3-2*t)
        Pw[:,0]=np.sign(Pw[:,0])*(np.minimum(ax,XB)+e*k)
        print('Ärmel eingezogen',SK)
    DY=float(os.environ.get('OV_DEPTH','0.76'))
    if DY!=1:
        body=np.abs(Pw[:,0])<0.22
        yc=0.5*(np.percentile(Pw[body,1],1)+np.percentile(Pw[body,1],99))
        Pw[:,1]=yc+(Pw[:,1]-yc)*DY
        BU=float(os.environ.get('OV_BACKUP','0.87'))
        if BU!=1:   # oberer Rücken (Schulterblatt bis Hals) zusätzlich flacher
            wz=np.clip((Pw[:,2]-0.05)/0.15,0,1); wb=(Pw[:,1]>yc).astype(float)
            Pw[:,1]=yc+(Pw[:,1]-yc)*(1+(BU-1)*wz*wb)
        print('Tiefe skaliert',DY,'Mitte',round(float(yc),3))
    WG=float(os.environ.get('OV_WEDGE','1'))
    if WG:
        zs=np.linspace(Pw[:,2].min(),0.30,40); yf=[]
        for z_ in zs:
            m=(np.abs(Pw[:,0])<0.18)&(np.abs(Pw[:,2]-z_)<0.015)
            yf.append(np.percentile(Pw[m,1],2) if m.sum()>5 else np.nan)
        yf=np.array(yf); ok=~np.isnan(yf); yf=np.interp(zs,zs[ok],yf[ok])
        zref=float(os.environ.get('OV_WEDGE_Z','0.12')); yt=np.interp(zref,zs,yf)
        d=np.clip(yt-yf,0,None)*WG                    # >0: Front steht weiter vor als an der Brust
        d[zs>zref]=0
        yc=np.median(Pw[np.abs(Pw[:,0])<0.2,1])
        dv=np.interp(Pw[:,2],zs,d,right=0)
        yfv=np.interp(Pw[:,2],zs,yf)
        fw=np.clip((yc-Pw[:,1])/np.maximum(yc-yfv,1e-3),0,1)   # 1 an der Front, 0 an der Mitte/Rücken
        Pw[:,1]+=dv*fw
        print('Keil begradigt, max',round(float(d.max()),4))
    NB=float(os.environ.get('OV_NECKBACK','0.012'))
    if NB:
        zmx=Pw[:,2].max(); yc=np.median(Pw[np.abs(Pw[:,0])<0.2,1])
        wx=np.clip((0.16-np.abs(Pw[:,0]))/0.04,0,1); wb=np.clip((Pw[:,1]-yc)/0.05,0,1)
        wz=np.clip((Pw[:,2]-(zmx-0.08))/0.06,0,1)
        Pw[:,2]-=NB*wx*wb*wz
        print('Nackenbund abgesenkt',NB)
    for k in allk:
        co=Wi@__import__('mathutils').Vector(Pw[k])
        for v in G[k]: v.co=co
    print('Taubin',TI)
key=lambda v:(round(v.co.x,5),round(v.co.y,5),round(v.co.z,5)); acc={}
for f in bm.faces:
    for v in f.verts: acc[key(v)]=acc.get(key(v),Vector((0,0,0)))+f.normal*f.calc_area()
vn=[acc[key(v)].normalized()[:] for v in bm.verts]
bm.to_mesh(ob.data)
for p in ob.data.polygons: p.use_smooth=True
ob.data.normals_split_custom_set_from_vertices(vn)
bpy.ops.export_scene.gltf(filepath=D+'sweater.glb',export_format='GLB')
print('sweater.glb', len(vn))
