"""Klassisch modellierte Grundschnitte als Quad-Netz (reines numpy, ohne bpy).

Aufbau wie genäht: Rumpf als Schlauch (Seitennähte bei s = 0 und 0,5), oben über die Schulternaht
geschlossen, Armloch und Halsausschnitt als echte Öffnungen. Ärmel, Kapuze und Rippkragen setzen
mit gemeinsamen Punkten an diesen Schleifen an. Alle Nähte liegen auf Kantenschleifen.

Ergebnis von build_top(): dict mit
  V (n,3), F (Liste von Index-Tupeln), rib (n,), dick (n,) Gewicht für doppelte Stofflage,
  dist: {"rille", "stepp", "saum"} Abstand (m) je Punkt zur nächsten Naht dieser Art,
  info: Punkte für Kordelösen und Ärmelenden.
Koordinaten: Blender (z oben, vorne = -y), Bügel bei z ~ 0.
"""
import math

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vnoise2(u, v, seed=0):
    """Glatte Wertrauschfunktion in 2D (für unregelmäßige Falten)."""
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu, v - iv
    fu = fu * fu * (3 - 2 * fu)
    fv = fv * fv * (3 - 2 * fv)

    def h(a, b):
        return np.modf(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453)[0] % 1.0

    return (h(iu, iv) * (1 - fu) * (1 - fv) + h(iu + 1, iv) * fu * (1 - fv) + h(iu, iv + 1) * (1 - fu) * fv + h(iu + 1, iv + 1) * fu * fv)


def stadium(s, W, T):
    """Punkt auf dem Stadion-Querschnitt nach Bogenlänge. s = 0: Seite +x, 0,25: Rücken (+y), 0,5: Seite -x, 0,75: vorne."""
    s = np.mod(s, 1.0)
    a = np.maximum(W - T, 0.0)
    L = 4 * a + 2 * np.pi * T
    d = s * L
    q = np.pi * T / 2
    x = np.zeros_like(d)
    y = np.zeros_like(d)
    # Viertelbogen rechts hinten
    m = d < q
    ang = np.where(m, d / np.maximum(T, 1e-9), 0)
    x = np.where(m, a + T * np.cos(ang), x)
    y = np.where(m, T * np.sin(ang), y)
    # Rückenfläche
    d1 = d - q
    m = (d1 >= 0) & (d1 < 2 * a)
    x = np.where(m, a - d1, x)
    y = np.where(m, T, y)
    # Halbbogen links
    d2 = d1 - 2 * a
    m = (d2 >= 0) & (d2 < 2 * q)
    ang = np.pi / 2 + d2 / np.maximum(T, 1e-9)
    x = np.where(m, -a + T * np.cos(ang), x)
    y = np.where(m, T * np.sin(ang), y)
    # Vorderfläche
    d3 = d2 - 2 * q
    m = (d3 >= 0) & (d3 < 2 * a)
    x = np.where(m, -a + d3, x)
    y = np.where(m, -T, y)
    # Viertelbogen rechts vorne
    d4 = d3 - 2 * a
    m = d4 >= 0
    ang = 1.5 * np.pi + d4 / np.maximum(T, 1e-9)
    x = np.where(m, a + T * np.cos(ang), x)
    y = np.where(m, T * np.sin(ang), y)
    return x, y


def superellipse(s, W, T, n=3.0):
    """Gefüllter Rumpfquerschnitt: Superellipse |x/W|^n + |y/T|^n = 1, gleichmäßig nach Bogenlänge.
    Gleiche Lage von s wie beim Stadion (0: Seite +x, 0,25: Rücken, 0,5: Seite -x, 0,75: vorne)."""
    key = (round(float(W), 6), round(float(T), 6), n)
    tab = _SE_CACHE.get(key)
    if tab is None:
        th = np.linspace(0.0, 2 * np.pi, 1441)
        c, sn = np.cos(th), np.sin(th)
        x = W * np.sign(c) * np.abs(c) ** (2.0 / n)
        y = T * np.sign(sn) * np.abs(sn) ** (2.0 / n)
        seg = np.hypot(np.diff(x), np.diff(y))
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        tab = (cum / cum[-1], x, y, cum[-1])
        if len(_SE_CACHE) > 4000:
            _SE_CACHE.clear()
        _SE_CACHE[key] = tab
    u, x, y, _ = tab
    s = np.mod(s, 1.0)
    return np.interp(s, u, x), np.interp(s, u, y)


_SE_CACHE = {}


def arc_from_side_se(s, W, T, n=3.0):
    superellipse(np.array([0.0]), W, T, n)
    L = _SE_CACHE[(round(float(W), 6), round(float(T), 6), n)][3]
    s = np.mod(s, 1.0)
    return np.minimum.reduce([s, np.abs(s - 0.5), 1 - s]) * L


def arc_from_side(s, W, T):
    """Bogenlänge vom nächsten Seitenpunkt (s = 0 oder 0,5)."""
    a = max(W - T, 0.0)
    L = 4 * a + 2 * math.pi * T
    s = np.mod(s, 1.0)
    return np.minimum.reduce([s, np.abs(s - 0.5), 1 - s]) * L


class Builder:
    def __init__(self):
        self.V = []
        self.F = []
        self.rib = []
        self.dick = []
        self.edges = {"rille": set(), "stepp": set(), "saum": set()}
        self.aussen = []  # Flächen, deren Vorderseite vom Körper weg zeigen muss (umgelegter Kragen)

    def v(self, p, rib=0.0, dick=0.0):
        self.V.append((float(p[0]), float(p[1]), float(p[2])))
        self.rib.append(rib)
        self.dick.append(dick)
        return len(self.V) - 1

    def quad(self, a, b, c, d):
        f = [a, b, c, d]
        # zusammenfallende Punkte (Pol, Kapuzenspitze) -> Dreieck
        out = []
        for i in f:
            if not out or out[-1] != i:
                out.append(i)
        if len(out) > 1 and out[0] == out[-1]:
            out.pop()
        if len(out) >= 3:
            self.F.append(tuple(out))

    def tag(self, kind, loop, closed=False):
        n = len(loop)
        for i in range(n if closed else n - 1):
            a, b = loop[i], loop[(i + 1) % n]
            if a != b:
                self.edges[kind].add((min(a, b), max(a, b)))

    def distances(self, kinds):
        V = np.array(self.V)
        E = set()
        for f in self.F:
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                E.add((min(a, b), max(a, b)))
        E = np.array(sorted(E))
        w = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) + 1e-9
        n = len(V)
        G = coo_matrix((np.concatenate([w, w]), (np.concatenate([E[:, 0], E[:, 1]]), np.concatenate([E[:, 1], E[:, 0]]))), shape=(n, n)).tocsr()
        out = {}
        for k in kinds:
            src = sorted({i for e in self.edges[k] for i in e})
            if not src:
                out[k] = np.full(n, 1.0)
                continue
            d = dijkstra(G, indices=src, min_only=True, limit=0.08)
            out[k] = np.where(np.isfinite(d), d, 1.0)
        return out


def catmull(points, n):
    """Gleichmäßig abgetastete Catmull-Rom-Kurve durch die Punkte (n Stützpunkte) + Tangenten."""
    P = np.array(points, dtype=float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    fine = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, 40, endpoint=False):
            t2, t3 = t * t, t * t * t
            fine.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    fine.append(P[-2])
    fine = np.array(fine)
    seg = np.linalg.norm(np.diff(fine, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    ts = np.linspace(0, L, n)
    pts = np.stack([np.interp(ts, cum, fine[:, k]) for k in range(3)], 1)
    tan = np.gradient(pts, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    return pts, tan, ts


def fold_field(x, z, y, lines, hem, z_sh):
    """Weiche Hängefalten: jede Falte läuft als Grat von (x0, z0) nach (x1, Saum), wird nach unten breiter.
    Gaußförmiger Grat mit flachen Tälern daneben; vorne und hinten leicht versetzt."""
    off = 0.012 if y > 0 else 0.0
    d_out = 0.0
    for ln in lines:
        x0, z0, x1, amp = ln[:4]
        L = ln[4] if len(ln) > 4 else None
        for sx in (-1.0, 1.0):
            if z > z0:
                continue
            f = (z0 - z) / max(z0 - hem, 1e-6)
            # unregelmäßig: links und rechts, vorne und hinten leicht verschieden
            jit = math.sin(x0 * 37.0 + sx * 1.3 + (2.1 if y > 0 else 0.0))
            amp_l = amp * (1 + 0.28 * jit)
            xc = sx * (x0 + (x1 - x0) * f + 0.011 * jit) + sx * off
            sig = 0.012 + 0.03 * f
            d = (x - xc) / sig
            g = math.exp(-d * d) - 0.3 * math.exp(-d * d / 6.0)
            env = float(smoothstep(z0, z0 - 0.08, z)) * (1 - 0.8 * float(smoothstep(hem + 0.16, hem + 0.02, z)))
            if L is not None:
                # kurze Zugfalte: x läuft über die Länge L, danach blendet sie aus
                f = min(1.0, (z0 - z) / L)
                xc = sx * (x0 + (x1 - x0) * f) + sx * off
                d = (x - xc) / (0.012 + 0.02 * f)
                g = math.exp(-d * d) - 0.3 * math.exp(-d * d / 6.0)
                env *= 1 - float(smoothstep(z0 - L * 0.55, z0 - L, z))
            d_out += amp_l * g * env
    # nicht über der Schulter (Bügel liegt dort auf)
    return d_out * float(smoothstep(0.0, 0.04, z_sh - z))


def kammer(p, u):
    """Steppkammer-Wölbung (Daunenjacke): u läuft in Metern entlang der Kammerrichtung."""
    k = p.get("kammern")
    if not k:
        return 0.0
    f = (u / k["h"]) % 1.0
    return k["amp"] * math.sin(math.pi * f) ** 0.55


def build_top(b, lod="detail"):
    p = b.p
    det = lod == "detail"
    N = 104 if det else 40
    dz = 0.0105 if det else 0.026
    B = Builder()

    def W(z):
        return b.wz(z)

    def T(z):
        return b.tz(z)

    hem = p["hem"]
    s_all = np.arange(N) / N
    zref = -0.3
    se_n = p.get("querschnitt_n", 3.0)
    if p.get("fill"):
        def stadium(s, W_, T_):  # noqa: F811 - gefüllt: Superellipse statt Stadion
            return superellipse(s, W_, T_, se_n)

        def arc_side(s, W_, T_):
            return arc_from_side_se(s, W_, T_, se_n)
    else:
        stadium = globals()["stadium"]
        arc_side = arc_from_side
    xr, _ = stadium(s_all, W(zref), T(zref))
    front = (s_all > 0.5)
    back = (s_all > 0) & (s_all < 0.5)
    nw = p["neck_w"]
    neck = (np.abs(xr) < nw) & (front | back)
    shoulder_neck = float(b.S(np.array(nw)))

    def ztop_of(j):
        x = xr[j]
        if neck[j]:
            depth = p["neck_df"] if front[j] else p["neck_db"]
            return shoulder_neck - depth * max(0.0, 1 - (x / nw) ** 2) ** p.get("neck_exp", 0.7)
        return float(b.S(np.array(x)))

    ztop = np.array([ztop_of(j) for j in range(N)])
    zsh = np.array([float(b.S(np.array(x))) for x in xr])
    R = int(round((ztop.max() - hem) / dz)) + 1
    # Armloch: um die Seiten, oberhalb von z_ab
    z_ab = p["arm_z"]
    hw = p["arm_hw"] if "arm_hw" in p else math.pi * T(z_ab) / 2 + p.get("arm_extra", 0.012)
    arc = arc_side(s_all, W(z_ab), T(z_ab))
    hole = arc <= hw
    z_side = hem + (ztop[0] - hem) * np.arange(R) / (R - 1)
    k_ab = int(np.searchsorted(z_side, z_ab))
    hcols = np.nonzero(hole)[0]
    # Randspalten des Armlochs (an Rumpfflächen angrenzend)
    hedge = {j for j in hcols if not hole[(j + 1) % N] or not hole[(j - 1) % N]}

    # rundes Armloch: Spalten am Armloch zur Achsel hin weich zusammenziehen,
    # damit die Naht als Bogen in die Seitennaht läuft statt als Ecke
    hs = max(abs(((s_all[j] + 0.5) % 1.0) - 0.5) for j in hcols if abs(((s_all[j] + 0.5) % 1.0) - 0.5) < 0.25) + 0.5 / N
    bw = p.get("arm_band", 0.11)
    q0 = p.get("arm_q0", 0.25)
    L_arm = min(p.get("arm_round", 0.075), 0.6 * (float(b.S(np.array(W(z_ab)))) - z_ab))

    z_b = z_side[k_ab]  # Reihen laufen schräg: nach Reihennummer (Spalte 0) rechnen

    def q_of(k):
        z = z_side[k]
        if k >= k_ab:
            u = min(1.0, (z - z_b) / L_arm)
            return q0 + (1 - q0) * (1 - (1 - u) ** 2)
        return q0 + (1 - q0) * float(smoothstep(z_b, z_b - 0.045, z))

    def s_eff(s, k):
        q = q_of(k)
        if q >= 0.999:
            return s
        for s0 in (0.0, 0.5):
            d = ((s - s0 + 0.5) % 1.0) - 0.5
            a = abs(d)
            if a >= hs + bw:
                continue
            if a <= hs:
                a2 = a * q
            else:
                t = (a - hs) / bw
                a2 = hs * q + t * (hs + bw - hs * q)
            return (s0 + math.copysign(a2, d)) % 1.0
        return s

    def taper_of(d):
        """Tiefe zur Schulter hin: am Bügel flach (Wurzelprofil), gefüllt rund wie über einer Schulter."""
        if p.get("fill"):
            u = min(1.0, max(0.0, d) / p.get("shoulder_round", 0.09))
            return max(0.16, math.sqrt(1 - (1 - u) ** 2))
        return max(0.22, math.sqrt(min(1.0, max(0.0, d) / 0.05)))

    row_pow = p.get("row_pow", 2.5)
    idx = np.full((R, N), -1, dtype=int)
    folds = p.get("folds", 0.0)
    for k in range(R):
        for j in range(N):
            if k == R - 1:
                continue
            if hole[j] and j not in hedge and k > k_ab:
                continue
            f = k / (R - 1)
            # Verlauf zum Ausschnitt nur oben, damit die Spalten unten nicht verscheren
            z = hem + (ztop[0] - hem) * f + (ztop[j] - ztop[0]) * f ** row_pow
            # zur Schulter hin flacher (Bügel), weich statt Knick in der letzten Reihe
            taper = taper_of(zsh[j] - z)
            bump = kammer(p, z - hem) * float(smoothstep(0.0, 0.03, zsh[j] - z))
            if bump > 0 and (hole[j] or j in hedge or abs(xr[j]) > W(z) - 0.05):
                # am Armloch keine Wölbung, sonst klafft die Naht zum Ärmel
                bump *= float(smoothstep(z_ab - 0.01, z_ab - 0.06, z))
            x, y = stadium(np.array([s_eff(s_all[j], k)]), W(z) + bump, T(z) * taper + bump)
            x, y = float(x[0]), float(y[0])
            # weiche senkrechte Zugfalten unter den Bügelenden
            if p.get("fold_lines"):
                y += np.sign(y) * fold_field(x, z, y, p["fold_lines"], hem, zsh[j])
            elif folds > 0:
                y += np.sign(y) * folds * math.sin(x * 38.0 + 0.6 * math.sin(z * 9.0)) * float(smoothstep(0.0, -0.25, z)) * (1 - float(smoothstep(-0.55, -0.62, z)))
            rib = 1.0 if p["band"] > 0 and z < hem + p["band"] else 0.0
            idx[k, j] = B.v((x, y, z), rib=rib, dick=rib)
    # oberste Reihe: Schulter zusammennähen (vorne j und hinten N-j teilen sich den Punkt)
    k = R - 1
    for j in range(N):
        if neck[j]:
            z = ztop[j]
            taper = taper_of(zsh[j] - z)
            x, y = stadium(np.array([s_all[j]]), W(z), T(z) * taper)
            idx[k, j] = B.v((float(x[0]), float(y[0]), z))
    for j in range(N):
        if neck[j] or idx[k, j] >= 0:
            continue
        if hole[j] and j not in hedge:
            continue
        jm = (N - j) % N
        z = ztop[j]
        x = xr[j] if not hole[j] else float(stadium(np.array([s_all[j]]), W(z), T(z))[0][0])
        vi = B.v((x, 0.0, z))
        idx[k, j] = vi
        idx[k, jm] = vi
    for k in range(R - 1):
        for j in range(N):
            j1 = (j + 1) % N
            if hole[j] and hole[j1] and k >= k_ab:
                continue
            a, b_, c, d = idx[k, j], idx[k, j1], idx[k + 1, j1], idx[k + 1, j]
            if min(a, b_, c, d) < 0:
                continue
            B.quad(a, b_, c, d)

    # Nähte am Rumpf: Seitennähte unter dem Armloch, Schulternaht
    for jc in (0, N // 2):
        B.tag("rille", [idx[k, jc] for k in range(0, k_ab + 1)])
    sh = [idx[R - 1, j] for j in range(N) if front[j] and not neck[j] and idx[R - 1, j] >= 0]
    xs_sh = [xr[j] for j in range(N) if front[j] and not neck[j] and idx[R - 1, j] >= 0]
    for sgn in (-1, 1):
        part = [v for v, x in sorted(zip(sh, xs_sh), key=lambda t: t[1]) if np.sign(x) == sgn]
        B.tag("rille", part)
        if p.get("stepp_schulter"):
            B.tag("stepp", part)
    # Bündchen-Ansatz am Saum
    if p["band"] > 0:
        kb = int(np.argmin(np.abs(z_side - (hem + p["band"]))))
        B.tag("rille", [idx[kb, j] for j in range(N)], closed=True)
    if p.get("kammern"):
        hk = p["kammern"]["h"]
        zc = hem + hk
        while zc < z_side[k_ab] - 0.02:
            kk = int(np.argmin(np.abs(z_side - zc)))
            ring = [idx[kk, j] for j in range(N) if idx[kk, j] >= 0]
            B.tag("rille", ring, closed=True)
            B.tag("stepp", ring, closed=True)
            zc += hk
    hem_loop = [idx[0, j] for j in range(N)]
    if p.get("saum_stepp"):
        B.tag("saum", hem_loop, closed=True)

    # Armlochschleifen
    loops = {}
    for side, s0 in ((1, 0.0), (-1, 0.5)):
        cols = sorted(hcols, key=lambda j: ((s_all[j] - s0 + 0.5) % 1.0) - 0.5)
        cols = [j for j in cols if abs(((s_all[j] - s0 + 0.5) % 1.0) - 0.5) < 0.25]
        jl, jr = cols[0], cols[-1]
        bottom = [idx[k_ab, j] for j in cols]
        up = [idx[k, jr] for k in range(k_ab + 1, R)]
        down = [idx[k, jl] for k in range(R - 2, k_ab, -1)]
        loop = bottom + up + down
        loops[side] = loop
    # Halsschleife: vorne Mitte beginnend
    neck_front = [j for j in range(N) if neck[j] and front[j]]
    neck_back = [j for j in range(N) if neck[j] and back[j]]
    jr_out = max(neck_front) + 1
    jl_out = min(neck_front) - 1
    cf = 3 * N // 4
    nf_right = [idx[R - 1, j] for j in range(cf, max(neck_front) + 1)]
    nf_left = [idx[R - 1, j] for j in range(min(neck_front), cf)]
    neck_loop = nf_right + [idx[R - 1, jr_out % N]] + [idx[R - 1, j] for j in sorted(neck_back)] + [idx[R - 1, jl_out % N]] + nf_left
    # Richtung: nach nf_right (x>0) über den Rücken zurück; neck_back aufsteigend = x fallend
    info = {"neck_loop": neck_loop, "idx": idx, "k_ab": k_ab}

    for side in (1, -1):
        if p.get("aermellos"):
            # Armloch eingefasst: Saum mit Steppnaht, doppelte Lage
            B.tag("saum", loops[side], closed=True)
            for i in loops[side]:
                B.dick[i] = 1.0
        else:
            sleeve(B, b, loops[side], side, det, info)
    if p.get("raglan"):
        # Raglannaht: von der Achsel schräg zum Halsausschnitt (vorne und hinten, beide Seiten)
        nf = [j for j in range(N) if neck[j] and front[j]]
        nb = [j for j in range(N) if neck[j] and back[j]]
        for s0 in (0.0, 0.5):
            cols = [j for j in hcols if abs(((s_all[j] - s0 + 0.5) % 1.0) - 0.5) < 0.25]
            for jh in (min(cols, key=lambda j: ((s_all[j] - s0 + 0.5) % 1.0)), max(cols, key=lambda j: ((s_all[j] - s0 + 0.5) % 1.0))):
                face = nf if front[jh] else nb
                jn = min(face, key=lambda j: abs(((s_all[j] - s_all[jh] + 0.5) % 1.0) - 0.5))
                d = ((s_all[jn] - s_all[jh] + 0.5) % 1.0) - 0.5
                path = []
                for k in range(k_ab, R):
                    f = (k - k_ab) / (R - 1 - k_ab)
                    jc = int(round((s_all[jh] + d * f) * N)) % N
                    jp = path[-1][1] if path else jc
                    step = 1 if ((jc - jp) % N) <= N // 2 else -1
                    jj = jp
                    while path and jj != jc:
                        jj = (jj + step) % N
                        path.append((k - 1, jj))
                    path.append((k, jc))
                line = [idx[k, j] for k, j in path if idx[k, j] >= 0]
                B.tag("rille", line)
                B.tag("stepp", line)

    def surf_walk(vi_loop, d):
        """Vom Halspunkt aus die Spalte am Rumpf hinab bis zur Bogenlänge d: Punkt und Normale."""
        kj = info["kj"].get(vi_loop)
        if kj is None:
            P = np.array(B.V[vi_loop])
            return P, np.array([0.0, 0.0, 1.0])
        k0, j = kj
        acc = 0.0
        prev = np.array(B.V[idx[k0, j]])
        k = k0
        while k > 1 and idx[k - 1, j] >= 0:
            nxt = np.array(B.V[idx[k - 1, j]])
            seg = float(np.linalg.norm(nxt - prev))
            if acc + seg >= d:
                f = (d - acc) / max(seg, 1e-9)
                P = prev + (nxt - prev) * f
                break
            acc += seg
            prev = nxt
            k -= 1
        else:
            P = prev
        kk = max(1, min(R - 2, k))
        a = np.array(B.V[idx[kk + 1, j]]) - np.array(B.V[idx[kk - 1, j]])
        jl, jr = (j - 1) % N, (j + 1) % N
        if idx[kk, jl] >= 0 and idx[kk, jr] >= 0:
            c = np.array(B.V[idx[kk, jr]]) - np.array(B.V[idx[kk, jl]])
            n = np.cross(a, c)
        else:
            n = np.array([P[0], P[1], 0.0])
        n /= np.linalg.norm(n) + 1e-12
        if n.dot(np.array([P[0], P[1], 0.15])) < 0:
            n = -n
        return P, n

    kj = {}
    for j in range(N):
        if idx[R - 1, j] >= 0 and front[j]:
            kj.setdefault(idx[R - 1, j], (R - 1, j))
    for j in range(N):
        if idx[R - 1, j] >= 0 and back[j]:
            kj.setdefault(idx[R - 1, j], (R - 1, j))
    info["kj"] = kj
    info["surf_walk"] = surf_walk
    info["neck_front_z"] = float(B.V[neck_loop[0]][2])

    if p.get("leiste"):
        # Knopfleiste: zwei senkrechte Nähte bei x = ±halbe Breite, unten quer verbunden
        lw, ll = p["leiste"]["w"], p["leiste"]["l"]
        zn = info["neck_front_z"]
        cols = []
        for sx in (-1, 1):
            cand = [j for j in range(N) if front[j]]
            jx = min(cand, key=lambda j: abs(xr[j] - sx * lw))
            line = [idx[k, jx] for k in range(R - 1, -1, -1) if idx[k, jx] >= 0 and B.V[idx[k, jx]][2] > zn - ll]
            B.tag("rille", line)
            B.tag("stepp", line)
            cols.append((jx, line))
        kb = min(int(np.argmin(np.abs(np.array([B.V[idx[k, cols[0][0]]][2] if idx[k, cols[0][0]] >= 0 else 9 for k in range(R)]) - (zn - ll)))), R - 2)
        j0, j1 = sorted((cols[0][0], cols[1][0]))
        bottom = [idx[kb, j] for j in range(j0, j1 + 1) if idx[kb, j] >= 0]
        B.tag("rille", bottom)
        B.tag("stepp", bottom)

    n_kragen = len(B.V)
    if p.get("hood"):
        hood(B, b, neck_loop, det, info)
    elif p.get("polokragen"):
        polokragen(B, b, neck_loop, det, info)
    elif p.get("stehkragen"):
        stehkragen(B, b, neck_loop, det, info)
    elif p.get("collar_h"):
        collar(B, b, neck_loop, det, info)
    else:
        B.tag("saum", neck_loop, closed=True)
    # Kragen/Kapuze: bleiben in der Stoffsimulation fest (sonst klappt die Kapuze ohne Kopf zusammen)
    info["kragen_v"] = (n_kragen, len(B.V))

    V = np.array(B.V)
    dist = B.distances(["rille", "stepp", "saum"])
    return {"V": V, "F": B.F, "rib": np.array(B.rib), "dick": np.array(B.dick), "dist": dist, "info": info, "aussen": B.aussen}


def _achsel(Ps, inn, b, side):
    """Gefüllt: Ärmelinnenseite unter der Achsel an die Rumpfseite legen und glätten.
    So entsteht weder ein Fenster zwischen Ärmel und Rumpf noch ein Einschnitt in den Rumpf."""
    p = b.p
    G = np.array(Ps)  # Ringe x Umfang x 3
    Wn = np.array(inn)
    R_, n, _ = G.shape
    n_se = p.get("querschnitt_n", 3.0)
    za = p["arm_z"]

    def torso_x(P):
        zz = P[..., 2]
        Wz = b.wz(zz)
        Tz = b.tz(zz)
        yy = np.minimum(np.abs(P[..., 1]) / Tz, 1.0)
        return Wz * (1 - yy ** n_se) ** (1.0 / n_se)

    def hug(G):
        xt = torso_x(G)
        gap = side * G[..., 0] - xt
        zw = smoothstep(za + 0.012, za - 0.01, G[..., 2])
        wgt = Wn * zw * (1 - smoothstep(0.03, 0.06, gap))
        gap2 = gap + (0.0025 - gap) * wgt
        # nie in den Rumpf (unterhalb der Achsel)
        gap2 = np.where(G[..., 2] < za, np.maximum(gap2, 0.002 * (Wn > 0.2)), gap2)
        G[..., 0] = side * (xt + gap2)

    zone = None
    for _ in range(10):
        hug(G)
        zone = Wn * smoothstep(za + 0.04, za + 0.005, G[..., 2]) * (1 - smoothstep(za - 0.06, za - 0.11, G[..., 2]))
        avg = G.copy()
        avg[1:-1] = 0.25 * (G[:-2] + G[2:] + np.roll(G[1:-1], 1, axis=1) + np.roll(G[1:-1], -1, axis=1))
        G[1:-1] += 0.6 * zone[1:-1, :, None] * (avg[1:-1] - G[1:-1])
    hug(G)
    for r in range(1, R_):
        Ps[r] = G[r]


def sleeve(B, b, loop, side, det, info):
    p = b.p
    Q = np.array([B.V[i] for i in loop])
    c0 = Q.mean(0)
    n0 = np.array([side, 0.0, -0.15])
    n0 /= np.linalg.norm(n0)
    pts = [c0] + [(side * x, y, z) for x, y, z in p["sleeve"]]
    radii = list(p["sleeve_r"])
    L_est = sum(np.linalg.norm(np.array(pts[i + 1]) - np.array(pts[i])) for i in range(len(pts) - 1))
    step = 0.0105 if det else 0.03
    n_r = max(int(L_est / step), 6)
    C, Tg, ts = catmull(pts, n_r)
    L = ts[-1]
    # Radien entlang der Länge (erste Stütze = Armloch)
    knots = np.concatenate([[0], np.cumsum([np.linalg.norm(np.array(pts[i + 1]) - np.array(pts[i])) for i in range(len(pts) - 1)])])
    knots = knots / knots[-1] * L
    rr = np.interp(ts, knots[1:], radii)
    if p.get("fill") and not p.get("koerper"):
        # gefüllt: Ärmelinnenseite liegt am Rumpf an statt ihn zu schneiden (keine Löcher unter der Achsel)
        for r_i in range(len(ts)):
            z = C[r_i][2]
            x_min = float(b.wz(np.array(z))) + rr[r_i] * 1.0 + 0.003
            wgt = float(smoothstep(0.03, 0.12, ts[r_i]))
            xc = side * C[r_i][0]
            if xc < x_min:
                C[r_i][0] = side * (xc + (x_min - xc) * wgt)
        Tg = np.gradient(C, axis=0)
        Tg /= np.linalg.norm(Tg, axis=1, keepdims=True)
    sy = p["sleeve_y"]
    yax = np.array([0.0, 1.0, 0.0])

    def frame(t):
        a = np.cross(yax, t)
        return a / np.linalg.norm(a)

    a0 = frame(Tg[0])
    rel = Q - c0
    phi = np.unwrap(np.arctan2(rel @ yax / sy, rel @ a0))
    if phi[-1] < phi[0]:
        # Umlaufsinn an die Ellipse anpassen
        loop = [loop[0]] + loop[:0:-1]
        Q = np.array([B.V[i] for i in loop])
        rel = Q - c0
        phi = np.unwrap(np.arctan2(rel @ yax / sy, rel @ a0))
    n = len(loop)
    uni = phi[0] + 2 * np.pi * np.arange(n) / n
    # Ellipse am Ärmelanfang an das Armloch anpassen (sonst ragt die Unterseite
    # unter die Achsel und faltet sich in den Rumpf)
    ua, uy = rel @ a0, rel @ yax
    ra0 = (ua.max() - ua.min()) / 2
    ry0 = (uy.max() - uy.min()) / 2
    off = a0 * (ua.max() + ua.min()) / 2 + yax * (uy.max() + uy.min()) / 2
    fit_len = p.get("sleeve_fit", 0.35) * L
    cuff = p.get("cuff", 0.0)
    cuff_r = p.get("cuff_r", rr[-1])
    rings = [list(loop)]
    Ps = [Q.copy()]
    inn = [np.zeros(len(loop))]
    blend_len = 0.09
    for r_i in range(1, len(ts)):
        t = ts[r_i]
        a = frame(Tg[r_i])
        al = float(smoothstep(0.0, blend_len, t))
        ph = phi + (uni - phi) * float(smoothstep(0.0, 0.25 * L, t))
        r = rr[r_i]
        # Falten: unregelmäßig, am Ärmelende gestaut
        fold_env = 0.0022 + 0.0035 * float(smoothstep(L - 0.16, L - 0.02, t))
        if p.get("fill"):
            # schräge Zugfalten statt Ringe: Rauschen entlang einer gedrehten Achse
            fold_env = 0.0034 + 0.003 * float(smoothstep(L - 0.18, L - 0.02, t))
            noise = (vnoise2(ph * 1.3 + side * t * 9.0 + 3 * side, t * 7.0 - ph * 0.55, 3) - 0.5) * 2 + 0.45 * (vnoise2(ph * 2.7 - side * t * 14.0, t * 17.0 + ph * 0.4, 7) - 0.5) * 2
        else:
            noise = (vnoise2(ph * 1.6 + 3 * side, t * 14.0, 3) - 0.5) * 2 + 0.5 * (vnoise2(ph * 3.1, t * 31.0, 7) - 0.5) * 2
        if p.get("fill"):
            # Innenseite (zum Rumpf) glatt, damit der Ärmel anliegt ohne einzuschneiden
            inner = -np.cos(ph) * a[0] * side
            noise = noise * (1 - 0.85 * smoothstep(0.3, 0.9, inner))
        r_eff = r + fold_env * noise * float(smoothstep(0.04, 0.12, t))
        if p.get("kammern"):
            r_eff = r_eff + kammer(p, L - cuff - t + 0.02) * float(smoothstep(0.02, 0.06, t)) * (1 - float(smoothstep(L - cuff - 0.01, L - cuff + 0.005, t)))
        # Stauchfalten quer über dem Bündchen: ringförmig, Höhe wechselt um den Umfang
        stau = p.get("stau", 0.0)
        if stau > 0:
            zone = float(smoothstep(L - cuff - 0.16, L - cuff - 0.07, t)) * (1 - float(smoothstep(L - cuff - 0.02, L - cuff + 0.005, t)))
            wave = np.sin((L - t) / 0.032 * 2 * np.pi + 0.8 * np.sin(ph * 2 + side))
            r_eff = r_eff + stau * zone * wave * (0.65 + 0.35 * np.cos(ph - 0.6 * side))
        wf = float(smoothstep(0.0, fit_len, t))
        ra = ra0 * (1 - wf) + r_eff * wf
        ry = ry0 * (1 - wf) + r_eff * sy * wf
        ell = (C[r_i] + off * (1 - wf))[None, :] + np.outer(np.cos(ph) * ra, a) + np.outer(np.sin(ph) * ry, yax)
        slid = Q + n0[None, :] * t
        P = slid * (1 - al) + ell * al
        Ps.append(P)
        inn.append(smoothstep(-0.1, 0.5, -np.cos(ph) * a[0] * side))
    if p.get("fill") and not p.get("koerper"):
        _achsel(Ps, inn, b, side)
    for P in Ps[1:]:
        rings.append([B.v(P[i]) for i in range(n)])
    for r_i in range(len(rings) - 1):
        A, Bq = rings[r_i], rings[r_i + 1]
        for i in range(n):
            i1 = (i + 1) % n
            B.quad(A[i], A[i1], Bq[i1], Bq[i])
    if not p.get("raglan"):
        B.tag("rille", loop, closed=True)
    if p.get("stepp_armloch"):
        B.tag("stepp", loop, closed=True)
    end = rings[-1]
    if cuff > 0:
        # Rippbündchen: kurz eingehalten, dann gerades Rippband
        Ce, Te = C[-1], Tg[-1]
        a = frame(Te)
        B.tag("rille", end, closed=True)
        n_c = max(int(cuff / (0.0105 if det else 0.03)), 2)
        prev = end
        for ci in range(1, n_c + 1):
            t = ci / n_c
            ctr = Ce + Te * cuff * t
            ph = uni
            rc = cuff_r * (1 + 0.012 * math.sin(t * math.pi))
            P = ctr[None, :] + np.outer(np.cos(ph) * rc, a) + np.outer(np.sin(ph) * rc * sy * 1.08, yax)
            ring = [B.v(P[i], rib=1.0, dick=1.0) for i in range(n)]
            for i in range(n):
                i1 = (i + 1) % n
                B.quad(prev[i], prev[i1], ring[i1], ring[i])
            prev = ring
        for i in end:
            B.rib[i] = 1.0
        end = prev
    elif p.get("saum_stepp"):
        B.tag("saum", end, closed=True)
        # Saumumschlag: doppelte Lage
        for ring in rings[-4:]:
            for i in ring:
                B.dick[i] = 1.0
    info.setdefault("sleeve_end", {})[side] = end


def _slerp(a, b, t):
    d = float(np.clip(a @ b, -1.0, 1.0))
    om = math.acos(d)
    if om < 1e-6:
        return a
    return (math.sin((1 - t) * om) * a + math.sin(t * om) * b) / math.sin(om)


def hood_v2(B, b, neck_loop, det, info):
    """Kapuze als Schale um einen gedachten Kopf (Ellipsoid ce/R). Jede Spalte läuft vom Halspunkt über
    einen Mittelpunkt (Azimut phi0..pi, Gesichtsöffnung vorne) zum Scheitel in der Ebene x = 0.
    Der Radius wächst vom Halsansatz weich auf das Ellipsoid, dadurch keine Kante und kein Umschlag."""
    h = b.p["hood"]
    ce = np.array(h["ce"])
    R = np.array(h["R"])
    M = len(neck_loop)
    Rh = 18 if det else 7
    Nk = np.array([B.V[i] for i in neck_loop])
    sgn = 1.0 if Nk[M // 4, 0] > 0 else -1.0
    g0, g1 = h.get("crown", (1.25, 2.55))
    phi0 = math.radians(h.get("phi0", 28))
    em = math.radians(h.get("em", 8))
    tb = h.get("tb", 0.4)
    flach = h.get("flach", 0.0)  # Rücken der Kapuze liegt auf: hintere Hälfte in y abgeflacht
    n_vor = len(B.V)

    def unit(v):
        return v / (np.linalg.norm(v) + 1e-12)

    grid = np.full((Rh + 1, M + 1), -1, dtype=int)
    for col in range(M + 1):
        grid[0, col] = neck_loop[col % M]
    tops = {}
    for col in range(0, M // 2 + 1):
        u = col / M
        g = g0 + (g1 - g0) * (2 * u)
        d = np.array([0.0, -math.cos(g), math.sin(g)])
        tops[col] = d
        Rd = R.copy()
        if d[1] > 0:
            Rd[1] = R[1] * (1 - flach)
        vi = B.v(ce + Rd * d)
        grid[Rh, col] = vi
        grid[Rh, M - col] = vi
    for col in range(M + 1):
        s = col / M
        u = s if s <= 0.5 else 1 - s
        sg = sgn if s < 0.5 else -sgn
        N0 = Nk[col % M]
        Rn = R.copy()
        if N0[1] > ce[1]:
            Rn[1] = R[1] * (1 - flach)
        q0 = (N0 - ce) / Rn
        rho0 = float(np.linalg.norm(q0))
        db = q0 / rho0
        phi = phi0 + (math.pi - phi0) * (2 * u)
        dm = np.array([sg * math.sin(phi) * math.cos(em), -math.cos(phi) * math.cos(em), math.sin(em)])
        dt = tops[min(col, M - col)]
        for r in range(1, Rh):
            t = r / Rh
            d = unit(_slerp(unit(_slerp(db, dm, t)), unit(_slerp(dm, dt, t)), t))
            # liegt der Halspunkt außerhalb der Schale, wölbt sich die Kapuze unten weiter (kein Einziehen)
            kcol = max(1.0, rho0 / h.get("rho_max", 0.92))
            target = kcol + (1 - kcol) * float(smoothstep(tb * 0.5, 1.0, t))
            # Kapuze läuft unten an den Seiten breit über die Schulter aus (kein "Hals")
            target += h.get("flare", 0.0) * abs(math.sin(phi)) * (1 - float(smoothstep(0.1, 0.6, t)))
            rho = rho0 + (target - rho0) * float(smoothstep(0.0, tb, t))
            Rd = R.copy()
            if d[1] > 0:
                Rd[1] = R[1] * (1 - flach)  # Rückseite liegt flacher auf dem Rücken
            P = ce + Rd * d * rho
            grid[r, col] = B.v(P)
    # Untere Reihen sacken auf Schultern und Rücken ab (kein Pilzrand über der Schulter)
    lie = h.get("liegen", 0.0)
    if lie > 0:
        from scipy.spatial import cKDTree
        Vt = np.array(B.V[:n_vor])
        tree = cKDTree(Vt[:, :2])
        lt0, lt1 = h.get("liegen_t", (0.12, 0.55))
        dz = np.zeros((Rh + 1, M + 1))
        for r in range(1, Rh):
            t = r / Rh
            w = lie * (1 - float(smoothstep(lt0, lt1, t)))
            if w <= 0:
                continue
            for col in range(1, M):
                u = col / M
                u = u if u <= 0.5 else 1 - u
                wc = w * float(smoothstep(0.06, 0.16, u))
                P = np.array(B.V[grid[r, col]])
                near = tree.query_ball_point(P[:2], 0.022)
                zs = [Vt[i, 2] for i in near if Vt[i, 2] < P[2]]
                if zs:
                    zt = max(zs) + h.get("liegen_abstand", 0.007)
                    dz[r, col] = wc * max(0.0, P[2] - zt)
        # Verschiebung glätten, damit keine Zacken oder Umschläge entstehen
        for _ in range(6):
            sm = dz.copy()
            sm[1:-1, 1:-1] = 0.2 * (dz[1:-1, 1:-1] * 2 + dz[:-2, 1:-1] + dz[2:, 1:-1] + 0.5 * (dz[1:-1, :-2] + dz[1:-1, 2:]))
            sm[0, :] = 0
            sm[Rh, :] = 0
            dz = sm
        # monoton: weiter oben nie stärker absenken als die Reihe darunter + Höhenzuwachs
        seen = set()
        for r in range(1, Rh):
            for col in range(1, M):
                vi = grid[r, col]
                if vi in seen or dz[r, col] <= 0:
                    continue
                seen.add(vi)
                x, y, z = B.V[vi]
                B.V[vi] = (x, y, z - float(dz[r, col]))
    for r in range(Rh):
        for col in range(M):
            B.quad(grid[r, col], grid[r, col + 1], grid[r + 1, col + 1], grid[r + 1, col])
    B.tag("rille", neck_loop, closed=True)
    B.tag("stepp", neck_loop, closed=True)
    mid = [grid[r, M // 2] for r in range(Rh + 1)] + [grid[Rh, col] for col in range(M // 2 - 1, -1, -1)]
    B.tag("rille", mid)
    B.tag("stepp", mid)
    edge_l = [grid[r, 0] for r in range(Rh + 1)]
    edge_r = [grid[r, M] for r in range(Rh + 1)]
    B.tag("saum", edge_l)
    B.tag("saum", edge_r)
    for col in (0, 1, M - 1, M):
        for r in range(Rh + 1):
            B.dick[grid[r, col]] = 1.0
    info["oesen"] = [(grid[2, 1], grid[2, 0]), (grid[2, M - 1], grid[2, M])]


def hood(B, b, neck_loop, det, info):
    """Kapuze: Spalten entlang der Halsschleife (vorne Mitte -> rechts -> Rücken -> links -> vorne Mitte),
    Reihen vom Halsansatz bis zur Scheitelnaht (oberste Reihe paarweise vernäht). Die Spalten 0 und M
    sind die beiden Vorderkanten der Kapuzenöffnung."""
    p = b.p
    h = p["hood"]
    if "ce" in h:
        return hood_v2(B, b, neck_loop, det, info)
    c = np.array(h["c"])
    rx, ry, rz = h["r"]
    M = len(neck_loop)
    Rh = 18 if det else 7
    Nk = np.array([B.V[i] for i in neck_loop])
    sgn = 1.0 if Nk[M // 4, 0] > 0 else -1.0
    g0, g1 = h.get("crown", (1.32, 2.95))

    def top_pt(s):
        u = 1 - abs(2 * s - 1)  # 0 vorne, 1 hinten
        g = g0 + (g1 - g0) * u
        return c + np.array([0.0, -ry * math.cos(g), rz * math.sin(g)])

    bx, bxe, by = h.get("bx", 0.15), h.get("bx_edge", 0.085), h.get("by", 0.04)

    def bulge(s):
        u = s if s <= 0.5 else 1 - s
        sg = sgn if s < 0.5 else -sgn
        x = sg * math.cos(math.pi * u) ** 0.6 * (bxe + (bx - bxe) * math.sin(2 * math.pi * u))
        return np.array([x, by * math.sin(math.pi * u) ** 1.2, 0.0])

    ce = c + np.array(h.get("kuppel_c", (0.0, 0.01, -0.01)))
    re = np.array(h.get("kuppel_r", (0.135, 0.085, 0.15)))
    grid = np.full((Rh + 1, M + 1), -1, dtype=int)
    for col in range(M + 1):
        grid[0, col] = neck_loop[col % M]
    # Scheitel: Spalten col und M-col teilen den Punkt
    for col in range(0, M // 2 + 1):
        s = col / M
        vi = B.v(top_pt(s))
        grid[Rh, col] = vi
        grid[Rh, M - col] = vi
    for col in range(M + 1):
        s = col / M
        N0 = Nk[col % M]
        D = bulge(s)
        Tt = np.array(B.V[grid[Rh, col]])
        for r in range(1, Rh):
            t = r / Rh
            ramp = float(smoothstep(0.0, h.get("ramp", 1e-6), t))
            P = (1 - t) * N0 + t * Tt + D * math.sin(math.pi * t) ** h.get("bulge_exp", 0.6) * ramp
            # zur Kuppel runden: Richtung Ellipsoid um die Kapuzenmitte, an der Öffnungskante weniger
            u = s if s <= 0.5 else 1 - s
            w = math.sin(math.pi * t) ** 0.5 * float(smoothstep(0.0, 0.18, u)) * h.get("rund", 0.75) * ramp
            q = (P - ce) / re
            ln = np.linalg.norm(q)
            if ln > 1e-6:
                P = P + w * (ce + q / ln * re - P)
            grid[r, col] = B.v(P)
    for r in range(Rh):
        for col in range(M):
            B.quad(grid[r, col], grid[r, col + 1], grid[r + 1, col + 1], grid[r + 1, col])
    # Nähte: Kapuzenansatz (abgesteppt), Mittelnaht hinten + Scheitel
    B.tag("rille", neck_loop, closed=True)
    B.tag("stepp", neck_loop, closed=True)
    mid = [grid[r, M // 2] for r in range(Rh + 1)] + [grid[Rh, col] for col in range(M // 2 - 1, -1, -1)]
    B.tag("rille", mid)
    B.tag("stepp", mid)
    # Vorderkante: Saum mit Steppnaht, doppelte Lage
    edge_l = [grid[r, 0] for r in range(Rh + 1)]
    edge_r = [grid[r, M] for r in range(Rh + 1)]
    B.tag("saum", edge_l)
    B.tag("saum", edge_r)
    for col in (0, 1, M - 1, M):
        for r in range(Rh + 1):
            B.dick[grid[r, col]] = 1.0
    # Kordelösen: auf der Kante 2 Reihen über dem Hals, leicht nach innen
    info["oesen"] = [(grid[2, 1], grid[2, 0]), (grid[2, M - 1], grid[2, M])]


def collar(B, b, neck_loop, det, info):
    """Rippkragen: Band aus der Halsschleife, steht leicht auf und kippt nach außen."""
    p = b.p
    Nk = np.array([B.V[i] for i in neck_loop])
    ctr = Nk.mean(0)
    rows = 3 if det else 1
    hgt = p["collar_h"]
    prev = list(neck_loop)
    for r in range(1, rows + 1):
        t = r / rows
        ring = []
        for i, P in enumerate(Nk):
            out = P - ctr
            out[2] = 0
            ln = np.linalg.norm(out) + 1e-9
            out /= ln
            inward = ctr - P
            inward /= np.linalg.norm(inward) + 1e-9
            # Rippband liegt auf dem Körper und läuft zur Halsöffnung hin, leicht abstehend
            Q = P + inward * hgt * t * (1 - 0.4 * p.get("collar_up", 0.0)) + out * p.get("collar_out", 0.002) * math.sin(math.pi * t)
            # Band steht etwas auf (im Profil sichtbar), statt flach auf der Brust zu liegen
            Q[2] += hgt * p.get("collar_up", 0.0) * t
            ring.append(B.v(Q, rib=1.0, dick=1.0))
        n = len(ring)
        for i in range(n):
            i1 = (i + 1) % n
            B.quad(prev[i], prev[i1], ring[i1], ring[i])
        prev = ring
    for i in neck_loop:
        B.rib[i] = 1.0
    B.tag("rille", neck_loop, closed=True)
    B.tag("stepp", neck_loop, closed=True)
    info["collar_top"] = prev


def stehkragen(B, b, neck_loop, det, info):
    """Stehkragen (Half-Zip, Regenjacke, Bomber): steht senkrecht vom Halsausschnitt auf, oben leicht nach innen."""
    k = b.p["stehkragen"]
    h, lean = k.get("h", 0.065), k.get("lean", 0.01)
    rib = 1.0 if k.get("rippe") else 0.0
    Nk = np.array([B.V[i] for i in neck_loop])
    ctr = Nk.mean(0)
    rows = 6 if det else 2
    prev = list(neck_loop)
    for r in range(1, rows + 1):
        t = r / rows
        ring = []
        for P in Nk:
            inw = ctr - P
            inw[2] = 0
            inw /= np.linalg.norm(inw) + 1e-9
            # Oberkante umgeschlagen: letzte Reihe rundet nach innen ab
            Q = P + np.array([0, 0, h * t]) + inw * lean * t * t
            ring.append(B.v(Q, rib=rib, dick=1.0))
        n = len(ring)
        for i in range(n):
            i1 = (i + 1) % n
            B.quad(prev[i], prev[i1], ring[i1], ring[i])
        prev = ring
    for i in neck_loop:
        B.dick[i] = 1.0
    B.tag("rille", neck_loop, closed=True)
    B.tag("stepp", neck_loop, closed=True)
    B.tag("saum", prev, closed=True)
    info["collar_top"] = prev


def polokragen(B, b, neck_loop, det, info):
    """Polokragen: Steg steht auf, der Kragen fällt außen über und liegt auf Schultern, Brust und Rücken.
    Vorne offen über der Knopfleiste, mit Kragenspitzen."""
    k = b.p["polokragen"]
    hs, fall_b, fall_f = k.get("steg", 0.026), k.get("fall", 0.042), k.get("spitze", 0.07)
    lw = b.p.get("leiste", {}).get("w", 0.014)
    walk = info["surf_walk"]
    M = len(neck_loop)
    Nk = np.array([B.V[i] for i in neck_loop])
    ctr = Nk.mean(0)
    sgn = 1.0 if Nk[M // 4, 0] > 0 else -1.0
    rs = 3 if det else 1
    rf = 6 if det else 2
    grid = np.full((rs + rf + 1, M + 1), -1, dtype=int)
    for col in range(M + 1):
        grid[0, col] = neck_loop[col % M]
    for col in range(M + 1):
        u = col / M
        uu = u if u <= 0.5 else 1 - u
        side = sgn if u < 0.5 else -sgn
        P0 = Nk[col % M].copy()
        # vorne bis an die Kante der Knopfleiste
        if abs(P0[0]) < lw:
            P0[0] = side * lw
        inw = ctr - P0
        inw[2] = 0
        inw /= np.linalg.norm(inw) + 1e-9
        out = -inw
        for r in range(1, rs + 1):
            t = r / rs
            Q = P0 + np.array([0, 0, hs * t]) + inw * 0.003 * t
            grid[r, col] = B.v(Q, dick=1.0)
        top = P0 + np.array([0, 0, hs + 0.003]) + out * 0.003
        tip = float(smoothstep(0.09, 0.0, uu))
        L = fall_b + (fall_f - fall_b) * tip
        for r in range(1, rf + 1):
            sf = r / rf
            Ps, n = walk(neck_loop[col % M], L * sf)
            if abs(Ps[0]) < lw + 0.004 * tip:
                Ps = Ps.copy()
                Ps[0] = side * (lw + 0.004 * tip)
            # Spitzen laufen schräg nach außen
            Ps = Ps + np.array([side * 0.022 * tip * sf * sf, 0.0, 0.0])
            on = Ps + n * (0.0038 + 0.004 * (1 - sf))
            roll = top + out * (0.006 + 0.01 * sf) - np.array([0, 0, 0.012 * sf])
            w = float(smoothstep(0.0, 0.85, sf))
            Q = roll * (1 - w) + on * w
            grid[rs + r, col] = B.v(Q, dick=1.0)
    # Umschlag: der Kragen beginnt oben als eigene Lage mit umgekehrter Ausrichtung,
    # damit seine sichtbare Seite außen liegt (wie beim echten, umgelegten Kragen)
    fold = [B.v(B.V[grid[rs, c]], dick=1.0) for c in range(M + 1)]
    for r in range(rs):
        for col in range(M):
            B.quad(grid[r, col], grid[r, col + 1], grid[r + 1, col + 1], grid[r + 1, col])
    for r in range(rs, rs + rf):
        for col in range(M):
            a = fold[col] if r == rs else grid[r, col]
            bq = fold[col + 1] if r == rs else grid[r, col + 1]
            B.aussen.append(len(B.F))
            B.quad(bq, a, grid[r + 1, col], grid[r + 1, col + 1])
    B.tag("rille", neck_loop, closed=True)
    B.tag("stepp", neck_loop, closed=True)
    B.tag("saum", [grid[rs + rf, c] for c in range(M + 1)])
    for col in (0, M):
        B.tag("saum", [grid[r, col] for r in range(rs + rf + 1)])
    info["collar_top"] = [grid[rs + rf, c] for c in range(M + 1)]


def pocket_grid(p, det):
    """Kängurutasche in der Vorderansicht (x, z): Liste von (x, z), Flächen, Kantenarten."""
    k = p["pocket"]
    z0, z1, wb, wt, hs = k["z0"], k["z1"], k["wb"], k["wt"], k.get("hs", 0.035)
    nx = 34 if det else 12
    nz = 18 if det else 6
    pts = []
    for r in range(nz + 1):
        z = z0 + (z1 - z0) * r / nz
        q = float(np.clip((z - (z0 + hs)) / (z1 - z0 - hs), 0, 1))
        hwz = wt + (wb - wt) * (1 - q * q)
        for c in range(nx + 1):
            u = -1 + 2 * c / nx
            pts.append((u * hwz, z))
    F = []
    for r in range(nz):
        for c in range(nx):
            a = r * (nx + 1) + c
            F.append((a, a + 1, a + nx + 2, a + nx + 1))
    ids = lambda r, c: r * (nx + 1) + c  # noqa: E731
    # vernäht: oben, unten und unten die senkrechten Stücke; offen: Eingriffe
    sewn = [ids(0, c) for c in range(nx + 1)]
    top = [ids(nz, c) for c in range(nx + 1)]
    zs = [z0 + (z1 - z0) * r / nz for r in range(nz + 1)]
    side_l = [ids(r, 0) for r in range(nz + 1) if zs[r] <= z0 + hs + 1e-6]
    side_r = [ids(r, nx) for r in range(nz + 1) if zs[r] <= z0 + hs + 1e-6]
    open_l = [ids(r, 0) for r in range(nz + 1) if zs[r] >= z0 + hs - 1e-6]
    open_r = [ids(r, nx) for r in range(nz + 1) if zs[r] >= z0 + hs - 1e-6]
    return np.array(pts), F, {"naht": [sewn, top, side_l, side_r], "offen": [open_l, open_r]}
