"""Unsichtbare Körperform (Ghost-Mannequin) für die Stoffsimulation.

Mann, 1,90 m, 90 kg, gut gebaut (Referenz: Torso-Skulptur des Auftraggebers): breite Schultern mit
Deltamuskeln, kräftige Brust, V-Form zur Taille, leichter Bauch. Arme hängen leicht abgespreizt bis zum
Handgelenk, damit lange Ärmel gefüllt sind. Koordinaten wie die Grundschnitte: z = 0 am Halsansatz,
vorne ist -y, Meter. Die Form dient nur als Kollisionskörper und wird nie exportiert.
"""
import math

import numpy as np

# Rumpf: (z, halbe Breite W, halbe Tiefe T); dazwischen weich interpoliert
RUMPF = [
    (0.13, 0.060, 0.057),
    (0.03, 0.064, 0.060),
    (0.005, 0.078, 0.070),
    (-0.025, 0.118, 0.088),
    (-0.05, 0.158, 0.103),
    (-0.075, 0.180, 0.114),
    (-0.11, 0.192, 0.124),
    (-0.15, 0.198, 0.132),
    (-0.21, 0.190, 0.136),
    (-0.30, 0.176, 0.130),
    (-0.42, 0.160, 0.121),
    (-0.52, 0.164, 0.126),
    (-0.63, 0.178, 0.122),
    (-0.72, 0.172, 0.112),
    (-0.78, 0.150, 0.095),
]

# Armachse (rechte Seite, x > 0): Schultergelenk, Ellbogen, Handgelenk; Radien je Stütze
ARM = [(0.11, 0.0, -0.085), (0.172, 0.0, -0.125), (0.228, 0.004, -0.21), (0.258, 0.012, -0.42), (0.282, -0.012, -0.67)]
ARM_R = [0.045, 0.060, 0.051, 0.041, 0.029]


def arm_achse(abd=0.0):
    """Armachse, um das Schultergelenk zusätzlich um abd Grad abgespreizt (Ghost-Mannequin-Pose)."""
    pts = np.array(ARM, dtype=float)
    J = pts[1]
    a = math.radians(abd)
    c, s = math.cos(a), math.sin(a)
    out = pts.copy()
    for i in range(2, len(pts)):
        d = pts[i] - J
        out[i] = J + np.array([c * d[0] - s * d[2], d[1], s * d[0] + c * d[2]])
    return out


def _interp(z, col):
    zs = np.array([r[0] for r in RUMPF])[::-1]
    vs = np.array([r[col] for r in RUMPF])[::-1]
    return np.interp(z, zs, vs)


def W(z):
    return _interp(z, 1)


def T(z):
    return _interp(z, 2)


def _g(x, z, x0, z0, sx, sz):
    return math.exp(-((x - x0) / sx) ** 2 - ((z - z0) / sz) ** 2)


def rumpf_punkt(th, z, n=2.4):
    """Punkt auf dem Rumpf: Superellipse plus Muskeln (Brust, Schulterblätter, Bauch, Rückenrinne)."""
    w, t = W(z), T(z)
    c, s = math.cos(th), math.sin(th)
    x = w * math.copysign(abs(c) ** (2 / n), c)
    y = t * math.copysign(abs(s) ** (2 / n), s)
    d = 0.0
    if y < 0:  # vorne
        for sx in (-1, 1):
            d += 0.016 * _g(x, z, sx * 0.085, -0.19, 0.07, 0.06)  # Brustmuskel
        d += 0.012 * _g(x, z, 0.0, -0.53, 0.09, 0.07)  # Bauch
        d -= 0.004 * _g(x, z, 0.0, -0.2, 0.012, 0.12)  # Brustbeinrinne
    else:  # hinten
        for sx in (-1, 1):
            d += 0.012 * _g(x, z, sx * 0.095, -0.13, 0.06, 0.07)  # Schulterblatt
            d += 0.008 * _g(x, z, sx * 0.13, -0.3, 0.05, 0.1)  # Latissimus
        d -= 0.006 * _g(x, z, 0.0, -0.3, 0.014, 0.25)  # Wirbelsäule
        d += 0.012 * _g(x, z, 0.0, -0.03, 0.09, 0.05)  # Trapez/Nacken
    f = 1.0 if z < -0.01 else max(0.0, 1 - (z + 0.01) / 0.03)
    return np.array([x, y + math.copysign(d * f, y), z])


def rumpf(nu=72, nz=90):
    zs = np.linspace(RUMPF[-1][0], RUMPF[0][0], nz)
    V = []
    for z in zs:
        for i in range(nu):
            V.append(rumpf_punkt(2 * math.pi * i / nu, z))
    F = []
    for k in range(nz - 1):
        for i in range(nu):
            a, b = k * nu + i, k * nu + (i + 1) % nu
            F.append((a, b, b + nu, a + nu))
    # Deckel unten und oben
    for k, rev in ((0, True), (nz - 1, False)):
        c = len(V)
        V.append(np.array([0.0, 0.0, zs[k]]))
        for i in range(nu):
            a, b = k * nu + i, k * nu + (i + 1) % nu
            F.append((a, c, b) if rev else (a, b, c))
    return np.array(V), F


def arm(side, nu=40, step=0.012, abd=0.0):
    pts = np.array([(side * x, y, z) for x, y, z in arm_achse(abd)])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    L = seg.sum()
    knots = np.concatenate([[0], np.cumsum(seg)])
    ts = np.linspace(0, L, max(int(L / step), 8))
    C = np.stack([np.interp(ts, knots, pts[:, j]) for j in range(3)], 1)
    R = np.interp(ts, knots, ARM_R)
    # Deltamuskel: außen und vorn rund über dem Schultergelenk
    R = R + 0.01 * np.exp(-((ts - 0.1) / 0.05) ** 2)
    V, F = [], []
    for k in range(len(ts)):
        tg = C[min(k + 1, len(ts) - 1)] - C[max(k - 1, 0)]
        tg /= np.linalg.norm(tg)
        a = np.cross([0.0, 1.0, 0.0], tg)
        a /= np.linalg.norm(a)
        b = np.cross(tg, a)
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            V.append(C[k] + R[k] * (math.cos(ph) * a + 0.92 * math.sin(ph) * b))
    for k in range(len(ts) - 1):
        for i in range(nu):
            p0, p1 = k * nu + i, k * nu + (i + 1) % nu
            F.append((p0, p1, p1 + nu, p0 + nu))
    for k, rev in ((0, True), (len(ts) - 1, False)):
        c = len(V)
        V.append(C[k])
        for i in range(nu):
            p0, p1 = k * nu + i, k * nu + (i + 1) % nu
            F.append((p0, c, p1) if rev else (p0, p1, c))
    return np.array(V), F


def teile(abd=0.0):
    out = [rumpf()]
    for side in (1, -1):
        out.append(arm(side, abd=abd))
    return out


def koerper_objekt(name="koerper", voxel=0.006, abd=0.0):
    """Blender-Objekt: Rumpf und Arme als ein glattes, geschlossenes Netz (Voxel-Remesh)."""
    import bpy

    Vs, Fs, off = [], [], 0
    for V, F in teile(abd):
        Vs.append(V)
        Fs += [tuple(int(i) + off for i in f) for f in F]
        off += len(V)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in np.concatenate(Vs)], [], Fs)
    me.update()
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    rm = ob.modifiers.new("remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    sm = ob.modifiers.new("glatt", "SMOOTH")
    sm.factor = 0.8
    sm.iterations = 6
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob
