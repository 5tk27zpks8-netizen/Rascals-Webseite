import math
"""Grundschnitte. Jeder Schnitt liefert: Volumen (solid), Öffnungen, Masken (Rippe, Naht), Druckzonen, Details.
Maße in Metern, Blender-Achsen (x rechts, y hinten, z oben). Der Bügel sitzt bei z=0."""
import numpy as np
from sdf import smin, smax, smoothstep, round_rect2, ellipsoid, tube, plane, box, length, torus_ellipse


def gauss(d, w):
    return np.exp(-(d / w) ** 2)


# ---------------------------------------------------------------- Oberteile
class Top:
    """Oberteil am Bügel: Rumpf (flach, Stadion-Querschnitt), Ärmel als geplättete Schläuche."""

    kind = "top"
    voxel = 0.0045
    thickness = 0.0028

    def __init__(self, **kw):
        self.p = dict(
            w=0.225, t=0.036, t_top=0.006, hem=-0.68, band=0.0, band_w=0.018,
            shoulder_drop=0.40, neck_x=0.05, top=0.006,
            sleeve=[(0.21, -0.004, -0.085), (0.245, -0.016, -0.33), (0.258, -0.02, -0.595)],
            sleeve_r=[0.072, 0.062, 0.054], cuff=0.0, cuff_r=0.046, sleeve_y=0.5,
            sleeve_k=0.012, drape_frames=12, hood=None, neck=None, collar=None, pocket=None, zip=False,
            folds=0.0012,
        )
        self.p.update(kw)

    # Schulterlinie
    def S(self, x):
        p = self.p
        ax = np.sqrt(x * x + 0.0004)
        return p["top"] - p["shoulder_drop"] * np.maximum(ax - p["neck_x"], 0) * smoothstep(p["neck_x"] - 0.02, p["neck_x"] + 0.04, ax)

    def tz(self, z):
        p = self.p
        t = p["t"] + p["t_top"] * smoothstep(-0.5, -0.1, z)
        if p["band"] > 0:
            t = t - 0.006 * smoothstep(p["hem"] + p["band"] + 0.006, p["hem"] + p["band"] - 0.004, z)
        return t + 0.6 * self.bausch(z)

    def bausch(self, z):
        """Gefüllt: Stoff bauscht über dem Bündchen leicht aus."""
        p = self.p
        b = p.get("bausch", 0.0)
        if b <= 0 or p["band"] <= 0:
            return 0.0 * z
        zb = p["hem"] + p["band"]
        return b * smoothstep(zb - 0.002, zb + 0.03, z) * (1 - smoothstep(zb + 0.07, zb + 0.22, z))

    def wz(self, z):
        p = self.p
        w = p["w"] + 0.0 * z
        if p["band"] > 0:
            w = w - p["band_w"] * smoothstep(p["hem"] + p["band"] + 0.008, p["hem"] + p["band"] - 0.004, z)
        if p.get("ausstellen"):
            # gefüllt ohne Bündchen: Saum fällt leicht nach außen
            w = w + p["w"] * p["ausstellen"] * smoothstep(p["arm_z"] - 0.12, p["hem"], z)
        return w + self.bausch(z)

    def sleeves(self):
        p = self.p
        out = []
        for sx in (-1, 1):
            pts = [(sx * a, b, c) for a, b, c in p["sleeve"]]
            radii = list(p["sleeve_r"])
            if p["cuff"] > 0:
                a = np.array(pts[-1])
                b = np.array(pts[-2])
                d = (a - b) / np.linalg.norm(a - b)
                pts.append(tuple(a + d * 0.008))
                radii.append(p["cuff_r"] + 0.001)
                pts.append(tuple(a + d * (0.008 + p["cuff"])))
                radii.append(p["cuff_r"])
            out.append((pts, radii))
        return out

    def parts(self, P):
        x, y, z = P
        p = self.p
        t = self.tz(z)
        w = self.wz(z)
        d2 = round_rect2(x, y, w, t, t)
        torso = smax(d2, z - self.S(x), p.get("shoulder_k", 0.04))
        # Falten: weiche senkrechte Zugfalten von den Bügelenden
        f = p["folds"]
        if f > 0:
            phase = 0.6 * np.sin(z * 9.0)
            torso = torso + f * np.sin(x * 38.0 + phase) * smoothstep(0.0, -0.25, z) * (1 - smoothstep(-0.55, -0.62, z))
        sl = None
        for pts, radii in self.sleeves():
            d, s = tube(P, pts, radii, p["sleeve_y"])
            if f > 0:
                d = d + 1.4 * f * np.sin(s * 22.0) * smoothstep(0.6, 1.2, s)
                if p.get("cuff_folds"):
                    d = d + p["cuff_folds"] * np.sin(s * 52.0) * smoothstep(1.55, 1.8, s) * (1 - smoothstep(2.05, 2.15, s))
            sl = d if sl is None else np.minimum(sl, d)
        sl = smax(sl, z - (self.S(x) - 0.004), 0.02)
        parts = {"torso": torso, "sleeves": sl}
        if p["hood"]:
            h = p["hood"]
            parts["hood"] = ellipsoid(P, h["c"], h["r"])
        if p["pocket"]:
            k = p["pocket"]
            zc = (k["z0"] + k["z1"]) / 2
            hz = (k["z1"] - k["z0"]) / 2
            wq = k["wb"] + (k["wt"] - k["wb"]) * np.clip((z - k["z0"]) / (k["z1"] - k["z0"]), 0, 1)
            yf = -self.tz(z)
            parts["pocket"] = np.maximum(np.maximum(np.abs(x) - wq, np.abs(z - zc) - hz), np.abs(y - (yf + 0.0015)) - 0.0065)
        if p["collar"]:
            c = p["collar"]
            parts["collar"] = torus_ellipse(P, c["c"], c["rx"], c["ry"], c["tilt"], c["rad"])
        return parts

    def solid(self, P):
        p = self.p
        q = self.parts(P)
        d = q["torso"]
        if "hood" in q:
            d = smin(d, q["hood"], 0.03)
        d = smin(d, q["sleeves"], p["sleeve_k"])
        if "pocket" in q:
            d = np.minimum(d, q["pocket"])
        if "collar" in q:
            d = smin(d, q["collar"], 0.004)
        return d

    def openings(self, P):
        x, y, z = P
        p = self.p
        ops = {"saum": z - p["hem"]}
        q = self.parts(P)
        cuffs = None
        for pts, _ in self.sleeves():
            a = np.array(pts[-1])
            b = np.array(pts[-2])
            dvec = (a - b) / np.linalg.norm(a - b)
            pl = -plane(P, a, dvec)
            cyl = length(x - a[0], (y - a[1]), z - a[2]) - (self.sleeves()[0][1][-1] + 0.02)
            o = np.maximum(np.maximum(np.maximum(pl, cyl), 0.008 - q["torso"]), np.abs(q["sleeves"]) - 0.006)
            cuffs = o if cuffs is None else np.minimum(cuffs, o)
        ops["aermel"] = cuffs
        if p["neck"]:
            n = p["neck"]
            ops["hals"] = ellipsoid(P, n["c"], n["r"])
        return ops

    def masks(self, P):
        """Rippe (0..1) und Naht (0..1)."""
        x, y, z = P
        p = self.p
        q = self.parts(P)
        rib = np.zeros_like(x)
        seam = np.zeros_like(x)
        stitch = np.zeros_like(x)  # sichtbarer Nähfaden (heller als der Stoff)
        if p["band"] > 0:
            rib = np.maximum(rib, smoothstep(p["hem"] + p["band"] + 0.002, p["hem"] + p["band"] - 0.002, z))
            seam = np.maximum(seam, gauss(z - (p["hem"] + p["band"]), 0.003))
        else:
            seam = np.maximum(seam, 0.7 * gauss(z - (p["hem"] + 0.022), 0.0022))
            stitch = np.maximum(stitch, gauss(z - (p["hem"] + 0.022), 0.0012))
            if p.get("hem_double"):
                # 2,5 cm Umschlag: Kante als leichte Linie, zwei Steppnähte
                seam = np.maximum(seam, 0.8 * gauss(z - (p["hem"] + 0.029), 0.0018))
                seam = np.maximum(seam, 0.35 * gauss(z - (p["hem"] + 0.025), 0.004))
                stitch = np.maximum(stitch, gauss(z - (p["hem"] + 0.029), 0.0011))
        for pts, _ in self.sleeves():
            a = np.array(pts[-1])
            b = np.array(pts[-2])
            dvec = (a - b) / np.linalg.norm(a - b)
            along = -plane(P, a, dvec)  # Abstand vom Ärmelende nach innen
            # nur auf der Ärmelfläche (die Schnittebene kreuzt sonst den Rumpf und zeichnet dort Streifen)
            near = (length(x - a[0], y - a[1], z - a[2]) < 0.2) * smoothstep(0.006, 0.001, np.abs(q["sleeves"])) * (q["torso"] > 0.003)
            if p["cuff"] > 0:
                rib = np.maximum(rib, near * smoothstep(p["cuff"] + 0.004, p["cuff"] - 0.002, along))
                seam = np.maximum(seam, near * gauss(along - p["cuff"], 0.003))
            else:
                seam = np.maximum(seam, near * 0.7 * gauss(along - 0.022, 0.0025))
                stitch = np.maximum(stitch, near * gauss(along - 0.022, 0.0012))
                if p.get("hem_double"):
                    seam = np.maximum(seam, near * 0.8 * gauss(along - 0.029, 0.0018))
                    stitch = np.maximum(stitch, near * gauss(along - 0.029, 0.0011))
        # Armloch: dort, wo Ärmel und Rumpf ineinander laufen (nur oben)
        arm = gauss(q["sleeves"] - q["torso"], 0.004) * smoothstep(-0.22, -0.12, z)
        seam = np.maximum(seam, arm)
        # Schulternaht
        ax = np.abs(x)
        seam = np.maximum(seam, gauss(y - 0.0, 0.003) * smoothstep(p["neck_x"] + 0.02, p["neck_x"] + 0.05, ax) * (z > self.S(x) - 0.03) * (ax < p["sleeve"][0][0] - 0.005))
        if "hood" in q:
            hm = (y > 0.01) * (z > p["hood"]["c"][2] - p["hood"]["r"][2] * 0.85)
            seam = np.maximum(seam, gauss(x, 0.0032) * hm)
            # Mittelnaht der Kapuze: doppelte Steppnaht links und rechts
            stitch = np.maximum(stitch, (gauss(x - 0.0055, 0.0011) + gauss(x + 0.0055, 0.0011)) * hm)
        if "pocket" in q:
            # Kontur in der Vorderansicht (2D): auf der Taschenfläche ist der 3D-Abstand überall 0
            k = p["pocket"]
            zc = (k["z0"] + k["z1"]) / 2
            hz = (k["z1"] - k["z0"]) / 2
            wq = k["wb"] + (k["wt"] - k["wb"]) * np.clip((z - k["z0"]) / (k["z1"] - k["z0"]), 0, 1)
            d2 = np.maximum(np.abs(x) - wq, np.abs(z - zc) - hz)
            vorn = (y < 0) * (q["pocket"] < 0.008)
            # Eingriffe schräg (~20°): Grenze wandert nach oben nach innen
            side = np.clip((np.abs(x) - (k["wt"] - 0.035) + 0.36 * (z - k["z1"])) / 0.04, 0, 1) * smoothstep(k["z0"] + 0.05, k["z0"] + 0.09, z)
            seam = np.maximum(seam, gauss(d2, 0.0028) * (y < 0) * (1 - 0.5 * side))
            seam = np.maximum(seam, 0.7 * gauss(d2 + 0.007, 0.0016) * vorn * (1 - side))
            # Eingriff: dunkler Spalt unter der Kante
            seam = np.maximum(seam, side * gauss(d2 + 0.005, 0.006) * vorn)
            # Schatten unter der Taschenoberkante
            seam = np.maximum(seam, 0.75 * gauss(z - (k["z1"] - 0.007), 0.004) * vorn * (d2 < -0.004))
            stitch = np.maximum(stitch, gauss(d2 + 0.007, 0.0011) * vorn * (1 - side))
        if p["neck"]:
            n = p["neck"]
            dn = ellipsoid(P, n["c"], n["r"])
            rib = np.maximum(rib, p.get("neck_rib", 0.0) * smoothstep(0.022, 0.012, dn))
            seam = np.maximum(seam, gauss(dn - p.get("neck_seam", 0.012), 0.0025))
            if p.get("neck_rib", 0.0) > 0:
                stitch = np.maximum(stitch, gauss(dn - p.get("neck_seam", 0.012) - 0.003, 0.0011))
        if "collar" in q:
            rib = np.maximum(rib, smoothstep(0.006, 0.0, q["collar"]))
        return np.clip(rib, 0, 1), np.clip(seam, 0, 1), np.clip(stitch, 0, 1)


def hoodie(zip=False):
    return Top(
        t=0.056, t_top=0.004, drape_frames=8, hook_y=-0.042, shoulder_drop=0.55, hem=-0.72,
        sleeve=[(0.205, -0.006, -0.105), (0.252, -0.016, -0.345), (0.282, -0.02, -0.592)],
        sleeve_r=[0.074, 0.062, 0.058], sleeve_y=0.62, sleeve_k=0.008, cuff_folds=0.0045,
        band=0.062, band_w=0.018, cuff=0.068, cuff_r=0.044,
        hood=dict(c=(0.0, 0.042, -0.066), r=(0.124, 0.052, 0.132)),
        neck=dict(c=(0.0, -0.05, -0.022), r=(0.072, 0.056, 0.094)),
        neck_seam=0.014,
        pocket=None if zip else dict(z0=-0.585, z1=-0.395, wb=0.165, wt=0.125),
        zip=zip,
        zones={
            "brust-mitte": ("front", 0.0, -0.218),
            "brust-links": ("front", 0.11, -0.17),
            "brust-rechts": ("front", -0.11, -0.17),
            "ruecken-oben": ("back", 0.0, -0.172),
            "ruecken-mitte": ("back", 0.0, -0.36),
            "ruecken-vertikal": ("back", 0.0, -0.36, -90),
            "ruecken-vertikal-neben": ("back", -0.078, -0.36, -90),
            "brust-mitte-unten": ("front", 0.0, -0.32),
            "nacken": ("back", 0.0, -0.17),
        },
        details=["kordeln"],
    )


def tshirt_oversize():
    return Top(
        w=0.25, t=0.05, t_top=0.004, hem=-0.78, top=0.004, shoulder_drop=0.30, neck_x=0.075,
        sleeve=[(0.205, 0.0, -0.08), (0.268, -0.004, -0.205), (0.326, -0.005, -0.322)],
        sleeve_r=[0.08, 0.072, 0.066], sleeve_y=0.5, sleeve_k=0.012, drape_frames=6,
        neck=dict(c=(0.0, -0.035, 0.012), r=(0.082, 0.07, 0.075)), neck_rib=1.0, neck_seam=0.02,
        collar=dict(c=(0.0, 0.0, -0.022), rx=0.088, ry=0.034, tilt=0.55, rad=0.0085), hem_double=True,
        folds=0.0008,
        zones={
            "brust-mitte": ("front", 0.0, -0.2),
            "brust-links": ("front", 0.125, -0.165),
            "brust-rechts": ("front", -0.125, -0.165),
            "ruecken-oben": ("back", 0.0, -0.145),
            "ruecken-mitte": ("back", 0.0, -0.3),
            "nacken": ("back", 0.0, -0.06),
        },
        details=[],
    )


# ---------------------------------------------------------------- Caps
class Cap:
    """Sechs-Panel-Cap: Krone als Superellipsoid (vorne steiler/höher), Schirm als parametrische Fläche."""

    kind = "cap"
    voxel = 0.002
    thickness = 0.0022

    def __init__(self, curved=True, **kw):
        self.curved = curved
        self.p = dict(rx=0.092, ry=0.102, h=0.092, front=0.0, pw=2.15, bend=3.0 if curved else 0.35, brim=0.074, tilt=0.16 if curved else 0.06)
        self.p.update(kw)

    def zcut(self, x, y):
        # Unterkante fällt von hinten nach vorn stetig ab (keine Stufe an den Seiten)
        return -self.p["bend"] * x * x * smoothstep(self.p.get("cut_back", 0.03), -0.05, y)

    def crown(self, P):
        x, y, z = P
        p = self.p
        hz = p["h"] + p["front"] * smoothstep(0.05, -0.08, y)
        r = np.sqrt((x / p["rx"]) ** 2 + (y / p["ry"]) ** 2)
        zz = np.maximum(z, 0) / hz
        F = (r ** p["pw"] + zz ** p["pw"]) ** (1 / p["pw"]) - 1
        F = np.where(z < 0, r - 1, F)
        return F * min(p["rx"], p["h"])

    def solid(self, P):
        x, y, z = P
        c = np.maximum(self.crown(P), self.zcut(x, y) - 0.003 - z)
        btn = ellipsoid(P, (0, 0.0, self.p["h"] + 0.0005), (0.0085, 0.0085, 0.0058))
        return np.minimum(c, btn)

    def openings(self, P):
        x, y, z = P
        inner = np.sqrt((x / (self.p["rx"] * 0.995)) ** 2 + (y / (self.p["ry"] * 0.995)) ** 2) - 1
        bottom = np.maximum(z - (self.zcut(x, y) - 0.003), inner * 0.05)
        arch = ellipsoid(P, (0, 0.1, 0.0), (0.034, 0.05, 0.05))
        return {"boden": bottom, "verschluss": arch}

    def masks(self, P):
        x, y, z = P
        p = self.p
        # Paneelnähte und Ösen rechnet der Shader exakt aus der Position (scharf, unabhängig vom Netz)
        seam = np.zeros_like(x)
        # Steppnaht unten an der Krone
        return np.zeros_like(x), np.clip(seam, 0, 1), np.zeros_like(x)

    def quad_crown(self, n_th=160, n_rows=46):
        """Krone als sauberes Quad-Netz auf derselben Superellipsoid-Fläche wie crown():
        Spalten rund um die Krone (vorne = -y), Reihen von der Unterkante (inkl. Verschlussbogen) bis zum Knopf."""
        p = self.p
        pw, hz, rx, ry = p["pw"], p["h"], p["rx"], p["ry"]
        V, F = [], []
        grid = np.zeros((n_rows + 1, n_th), dtype=int)
        a_top = math.acos((0.0035 / rx) ** (pw / 2))
        for j in range(n_th):
            th = 2 * math.pi * j / n_th
            sx, sy = math.sin(th), -math.cos(th)
            xe, ye = rx * sx, ry * sy
            # Unterkante schließt bündig mit der Schirmunterseite ab (keine Lappen)
            zb = float(self.zcut(np.array(xe), np.array(ye))) - 0.0015
            # Verschlussbogen hinten (Ellipse wie openings()), unten weich ausgerundet statt Ecke
            if ye > 0:
                ax = abs(xe)
                q = 1 - (ax / 0.034) ** 2 - ((ye - 0.1) / 0.05) ** 2
                arch = 0.05 * math.sqrt(q) if q > 0 else 0.0
                # Ausrundung: Bogen und Unterkante gehen weich ineinander über (weiches Maximum statt Ecke)
                fil = 0.009 * float(smoothstep(0.056, 0.03, ax))
                k = 0.008
                hh = min(1.0, max(0.0, 0.5 + 0.5 * (fil - arch) / k))
                bogen = fil * hh + arch * (1 - hh) + k * hh * (1 - hh) * 0.5
                if ax < 0.056:
                    zb = max(zb, bogen)
            c = max(0.0, -zb)
            a_b = math.asin(min(1.0, max(0.0, zb) / hz) ** (pw / 2)) if zb > 0 else 0.0
            L = c + hz * (a_top - a_b)
            for i in range(n_rows + 1):
                t = i / n_rows
                # unten etwas dichter (Steppnaht, Kante), oben gleichmäßig
                d = L * (t * t * 0.25 + t * 0.75)
                if d < c:
                    r, z = 1.0, zb + d
                else:
                    a = a_b + (d - c) / hz
                    r = max(math.cos(a), 0.0) ** (2 / pw)
                    z = hz * max(math.sin(a), 0.0) ** (2 / pw)
                grid[i, j] = len(V)
                V.append((rx * r * sx, ry * r * sy, z))
        for i in range(n_rows):
            for j in range(n_th):
                j1 = (j + 1) % n_th
                F.append((grid[i, j], grid[i, j1], grid[i + 1, j1], grid[i + 1, j]))
        top = len(V)
        V.append((0.0, 0.0, hz))
        for j in range(n_th):
            F.append((grid[n_rows, j], grid[n_rows, (j + 1) % n_th], top))
        return np.array(V), F

    def brim_mesh(self, n_phi=96, n_r=20):
        p = self.p
        phim = np.radians(65)
        verts, seam, dists = [], [], []
        for i in range(n_phi + 1):
            phi = -phim + 2 * phim * i / n_phi
            ix, iy = p["rx"] * 0.995 * np.sin(phi), -p["ry"] * 0.995 * np.cos(phi)
            nx, ny = np.sin(phi) / p["rx"], -np.cos(phi) / p["ry"]
            nl = np.hypot(nx, ny)
            nx, ny = nx / nl, ny / nl
            # Schirmenden laufen tangential in die Krone aus (keine abstehenden Ecken von hinten)
            L = p["brim"] * np.cos(phi / phim * np.pi / 2) ** p.get("brim_exp", 0.9) + 0.0005
            for j in range(n_r + 1):
                t = j / n_r
                x, y = ix + nx * L * t, iy + ny * L * t
                z = float(self.zcut(np.array(x), np.array(y))) - p["tilt"] * L * t * t * 0.6 - p.get("brim_bend", p["bend"] * 0.35) * (x * x - ix * ix) * (1 if self.curved else 0)
                verts.append((x, y, z + 0.0016))
                dist_out = (1 - t) * L
                dists.append((dist_out, t * L))
                seam.append(float(np.clip(sum(np.exp(-((dist_out - 0.0055 * k) / 0.0011) ** 2) for k in range(1, 8)), 0, 1) * 0.5))
        faces = []
        for i in range(n_phi):
            for j in range(n_r):
                a = i * (n_r + 1) + j
                faces.append((a, a + 1, a + n_r + 2, a + n_r + 1))
        self.brim_dist = np.array(dists)  # (Abstand zur Außenkante, Abstand zur Krone)
        return np.array(verts), faces, np.array(seam)


def cap_gebogen():
    # Katalog: Krone Höhe zu Breite etwa 0,6; Logo sitzt dicht über der Schirmnaht
    c = Cap(curved=True, cut_back=0.105, brim_bend=2.3, h=0.084)
    c.p["zones"] = {"front-mitte": ("front", 0.0, 0.039), "ruecken-oben": ("back", 0.0, 0.05), "seite-links": ("left", 0.0, 0.05)}
    c.p["details"] = ["schirm", "schweissband", "riemen"]
    # Steppnähte: Riemenkanten 1,5 mm, Kronenunterkante 6,5 mm, Schirm 7 Reihen im Abstand 6,2 mm
    c.p["naht"] = {"stepp": [0.0015, -1], "saum": [0.0065, -1, 0, 0], "tasche": [-1, -1, 0.0085, 4], "stich": 2600}
    c.p["bounds"] = ((-0.11, 0.11), (-0.12, 0.12), (-0.04, 0.12))
    return c


# ---------------------------------------------------------------- Mützen
def _ellipse_bogen(rx, ry, s):
    """Winkel auf der Ellipse (vorne = -y) zu gleichmäßigen Bogenlängenanteilen s in [0, 1)."""
    th = np.linspace(0, 2 * np.pi, 4097)
    pts = np.stack([rx * np.sin(th), -ry * np.cos(th)], 1)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    return np.interp(s * cum[-1], cum, th), float(cum[-1])


def _normalen(P, wrap_cols=True):
    """Flächennormalen eines Gitters P[reihe, spalte] (Spalten laufen ringsum)."""
    ds = (np.roll(P, -1, axis=1) - np.roll(P, 1, axis=1)) if wrap_cols else np.gradient(P, axis=1)
    dr = np.gradient(P, axis=0)
    n = np.cross(dr, ds)
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)


class Beanie:
    """Rippstrick-Beanie mit Umschlag (Fisherman-Form, kurz, ohne Bommel), gefüllt wie auf einem Kopf.
    Zwei Stofflagen als Quad-Netz: Körper (Krone bis zur Bruchkante unten) und Umschlag (Bruchkante, außen hoch,
    oben ein gerundeter Wulst, der an der Krone anliegt). Die Rippen sind echte Geometrie: N Rippen rund um den
    Kopf, oben zur Mitte zusammenlaufend; die Rillen werden über die Vertexfarbe (AO) dunkler."""

    kind = "beanie"
    thickness = 0.003

    def __init__(self, **kw):
        self.p = dict(
            rx=0.086, ry=0.1, h=0.148,           # Kopfellipse, Höhe ab Bruchkante (Krone über dem Umschlag 9 cm)
            z_s=0.05, pw=2.2,                    # bis z_s senkrecht (volle Flanken), darüber Kuppel (Superellipse)
            umschlag=0.058, aussen=0.003,        # Umschlaghöhe, Umschlag steht so weit über den Körper
            rippen=56, tief=0.001,               # Rippenzahl ringsum (Vielfaches von 8: Strickkarte), Rippenhöhe (±)
            unruhe=0.0012,                       # leichte Unregelmäßigkeit der Krone, an der Spitze gerafft
            patch=None,                          # (x-halb, z-mitte, z-halb, Dicke) für den Aufnäher
            maschen_v=1.25,                      # Maschenreihen etwas niedriger als die Strick-Karte (Rippstrick)
            bommel=False,
        )
        self.p.update(kw)

    def r_n(self, z):
        """relativer Radius des Körpers in der Höhe z (1 = Kopfellipse)"""
        p = self.p
        t = np.clip((np.asarray(z, float) - p["z_s"]) / (p["h"] - p["z_s"]), 0, 1)
        return (1 - t ** p["pw"]) ** (1 / p["pw"])

    def netz(self, lod="detail"):
        """Quad-Netz je LOD. Rückgabe: V (n,3), F (Flächen), UV je Ecke (Liste wie F), Rille (0..1 je Punkt)."""
        p = self.p
        fein = lod == "detail"
        N, A, t = p["rippen"], p["tief"], self.thickness
        # Spalten je Rippe: Grat (0), Flanke, Rille (0,5), Flanke; Grat schmal und rund, Flanken fallen früh ab
        # (Katalog: helle Maschenstäbchen, breite dunkle Fugen)
        frac, gv = ([0.0, 0.28, 0.5, 0.72], [1.0, 0.2, -1.0, 0.2]) if fein else ([0.0, 0.5], [1.0, -1.0])
        s = np.array([(k + f) / N for k in range(N) for f in frac])
        g = np.tile(gv, N)
        nc = len(s)
        th, umfang = _ellipse_bogen(p["rx"], p["ry"], s)
        ex, ey = p["rx"] * np.sin(th), -p["ry"] * np.cos(th)
        hn = np.stack([np.sin(th) / p["rx"], -np.cos(th) / p["ry"]], 1)
        hn /= np.linalg.norm(hn, axis=1, keepdims=True)
        c, d_o = p["umschlag"], p["aussen"]
        rho_f = (d_o + t) / 2          # Bruchkante: Halbkreis um beide Lagen
        rho_t = 0.0035                 # Wulst oben am Umschlag

        # --- Körper: senkrecht von der Bruchkante bis z_s, darüber die Kuppel bis kurz vor den Scheitel
        pw, h, z_s = p["pw"], p["h"], p["z_s"]
        a1 = math.acos(0.02 ** (pw / 2))
        aa = np.linspace(0, a1, 2000)[1:]
        zs_ = np.linspace(rho_f, z_s, 200)
        rr = np.concatenate([np.ones_like(zs_), np.cos(aa) ** (2 / pw)])
        zz = np.concatenate([zs_, z_s + (h - z_s) * np.sin(aa) ** (2 / pw)])
        Rm = math.sqrt((p["rx"] ** 2 + p["ry"] ** 2) / 2)
        L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr) * Rm, np.diff(zz)))])
        z_vers = c - 0.009             # darunter verdeckt der Umschlag den Körper: wenige Reihen
        L_vers = float(np.interp(z_vers, zz, L))
        n_vers, n_sicht = (3, 27) if fein else (1, 11)
        Lr = np.concatenate([np.linspace(0, L_vers, n_vers + 1)[:-1], np.linspace(L_vers, L[-1], n_sicht)])
        r_rows = np.interp(Lr, L, rr)
        z_rows = np.interp(Lr, L, zz)
        PB = np.stack([ex[None, :] * r_rows[:, None], ey[None, :] * r_rows[:, None], np.broadcast_to(z_rows[:, None], (len(Lr), nc))], 2)
        nB = _normalen(PB)
        if np.mean(np.sum(nB[..., :2] * PB[..., :2], 2)) < 0:
            nB = -nB
        # gestrickt statt gedreht: Krone leicht unregelmäßig, zur Spitze hin stärker und gerafft (Abnahmen)
        tz = np.clip((z_rows - c) / (h - c), 0, 1)
        wob = (0.6 * np.sin(2 * th + 0.7) + 0.4 * np.sin(3 * th + 2.1))[None, :] * (0.25 + 0.75 * smoothstep(0.4, 1.0, tz))[:, None]
        raff = np.sin(7 * th + 0.4)[None, :] * (smoothstep(0.3, 0.06, r_rows) * (r_rows > 0.03))[:, None]
        PB = PB + nB * (p["unruhe"] * (wob + 0.6 * raff))[..., None]
        # Rippen laufen zum Scheitel hin flacher aus (Abnahmen), unten volle Höhe
        ampB = np.clip((r_rows - 0.04) / 0.56, 0, 1) ** 1.5
        PB = PB + nB * (A * ampB[:, None] * g[None, :])[..., None]
        vB = (Lr + rho_f) / 0.1 * p["maschen_v"]

        # --- Umschlag: Profil (Abstand d zur Körperfläche, Höhe z)
        n_fold, n_gerade, n_wulst = (6, 10, 4) if fein else (3, 2, 2)
        prof = []
        dc = (d_o - t) / 2
        for al in np.linspace(math.pi, 2 * math.pi, n_fold + 1):
            prof.append((dc + rho_f * math.cos(al), rho_f + rho_f * math.sin(al)))
        zg = list(np.linspace(rho_f, c - rho_t, n_gerade + 1)[1:])
        if fein:
            # dichtere Reihen über der Bruchkante: dort laufen die Rippen aus
            zg = [z for z in zg if z > rho_f + 0.0065] + [rho_f + 0.0018, rho_f + 0.0036, rho_f + 0.0055]
        if fein and p.get("patch"):
            # Reihen genau an der Ober- und Unterkante des Aufnähers: scharfe Stufe statt Rampe
            _, zm, zh, _ = p["patch"]
            for e in (zm - zh - 0.0012, zm - zh + 0.0012, zm + zh - 0.0012, zm + zh + 0.0012):
                zg = [z for z in zg if abs(z - e) > 0.0022] + [e]
        for z in sorted(zg):
            prof.append((d_o, z))
        n_gerade = len(zg)
        for al in np.linspace(0, math.pi / 2, n_wulst + 1)[1:]:
            prof.append((d_o - rho_t + rho_t * math.cos(al), c - rho_t + rho_t * math.sin(al)))
        prof = np.array(prof)
        lu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        rz = self.r_n(prof[:, 1])
        PU = np.stack([
            ex[None, :] * rz[:, None] + hn[None, :, 0] * prof[:, 0:1],
            ey[None, :] * rz[:, None] + hn[None, :, 1] * prof[:, 0:1],
            np.broadcast_to(prof[:, 1:2], (len(prof), nc)),
        ], 2)
        nU = _normalen(PU)
        # außen am geraden Teil zeigt die Normale vom Kopf weg
        mid = n_fold + n_gerade // 2
        if np.mean(np.sum(nU[mid, :, :2] * PU[mid, :, :2], 1)) < 0:
            nU = -nU
        gU = np.broadcast_to(g[None, :], (len(prof), nc)).copy()
        # an Bruchkante und Wulst laufen die Rippen flacher aus: Kanten fast gerade wie im Katalog
        kante = np.ones(len(prof))
        # Bruchkante: in den letzten 5 mm auf 40 % ausgeblendet, um die Kante selbst noch flacher (keine Zinnen)
        kante[: n_fold + 1] = 0.3 + 0.1 * np.clip((prof[: n_fold + 1, 0] - dc) / rho_f, 0, 1)
        # zur Oberkante hin (letzter Zentimeter und Wulst) fast glatt: gerade Kante mit leichter Welle
        zo = c - rho_t
        gerade = slice(n_fold + 1, n_fold + 1 + n_gerade)
        kante[gerade] = (1 - 0.55 * smoothstep(zo - 0.012, zo, prof[gerade, 1])) * (0.4 + 0.6 * smoothstep(rho_f, rho_f + 0.005, prof[gerade, 1]))
        kante[-n_wulst:] = np.linspace(0.4, 0.15, n_wulst)
        gU *= kante[:, None]
        if p.get("patch"):
            # Aufnäher: Rippen darunter flach, die Fläche liegt um die Patchdicke über den Graten (Stufe am Rand)
            xh, zm, zh, dicke = p["patch"]
            X, Y, Z = PU[..., 0], PU[..., 1], PU[..., 2]
            f = smoothstep(xh + 0.0015, xh - 0.0015, np.abs(X)) * smoothstep(zh + 0.0012, zh - 0.0012, np.abs(Z - zm)) * (Y < 0)
            gU = gU * (1 - f) + f * (1 + dicke / A)
        PU = PU + nU * (A * gU)[..., None]
        vU = lu / 0.1 * p["maschen_v"]

        # --- Flächen (Windung so, dass die Normale nach außen zeigt), UV je Ecke
        V, F, UV = [], [], []
        rille = []
        # zwei Maschenstäbchen (Strick-Karte: 8 je Kachel) je Rippe, eines mittig auf dem Grat; ringsum ganzzahlig
        u_col = (s + 0.25 / N) * N / 8.0
        u_end = (1 + 0.25 / N) * N / 8.0

        def gitter(P, vv, gg, flip):
            off = len(V)
            nr = P.shape[0]
            for i in range(nr):
                for j in range(nc):
                    V.append(tuple(float(q) for q in P[i, j]))
                    rille.append(float(np.clip((1 - gg[i, j]) / 2, 0, 1)))
            for i in range(nr - 1):
                for j in range(nc):
                    j1 = (j + 1) % nc
                    uj, uj1 = u_col[j], (u_col[j1] if j1 else u_end)
                    f = [off + i * nc + j, off + i * nc + j1, off + (i + 1) * nc + j1, off + (i + 1) * nc + j]
                    uv = [(uj, vv[i]), (uj1, vv[i]), (uj1, vv[i + 1]), (uj, vv[i + 1])]
                    if flip:
                        f, uv = f[::-1], uv[::-1]
                    F.append(tuple(f))
                    UV.append(uv)
            return off

        def ausrichten(P):
            # Windung (i, j) -> Normale = d/dj x d/di; Vorzeichen gegen die Außenrichtung prüfen
            dj = np.roll(P, -1, axis=1) - P
            di = np.gradient(P, axis=0)
            n = np.cross(dj, di)
            return n

        gB = np.broadcast_to(g[None, :] * ampB[:, None], PB.shape[:2])
        nb = ausrichten(PB)
        flipB = np.mean(np.sum(nb[..., :2] * PB[..., :2], 2) + nb[..., 2] * 0.2) < 0
        offB = gitter(PB, vB, gB, flipB)
        # Scheitel: Fächer zum Mittelpunkt
        top = len(V)
        V.append((0.0, 0.0, h + 0.0002))
        rille.append(0.0)
        last = offB + (PB.shape[0] - 1) * nc
        vtop = vB[-1] + 0.004 / 0.1
        for j in range(nc):
            j1 = (j + 1) % nc
            uj, uj1 = u_col[j], (u_col[j1] if j1 else u_end)
            f = [last + j, last + j1, top]
            uv = [(uj, vB[-1]), (uj1, vB[-1]), ((uj + uj1) / 2, vtop)]
            if flipB:
                f, uv = f[::-1], uv[::-1]
            F.append(tuple(f))
            UV.append(uv)
        nu = ausrichten(PU)
        flipU = np.mean(np.sum(nu[mid, :, :2] * PU[mid, :, :2], 1)) < 0
        gitter(PU, vU, gU, flipU)
        return np.array(V), F, UV, np.array(rille)


def beanie():
    # Katalog (Folie 41/42): kurze Fisherman-Beanie, breiter Umschlag (rund 0,39 der Höhe), grobe Rippe
    # (rund 54 Rippen ringsum, gut 1 cm), kein Bommel. Aufnäher 8 cm breit mittig vorne auf dem Umschlag.
    b = Beanie()
    # Patch 8 cm x 4,3 cm (products.json widthCm, Motiv mit Rand), 1,8 mm dick; füllt rund 74 % des Umschlags,
    # oben etwas mehr Rand als unten
    zm = 0.0285
    b.p["patch"] = (0.0395, zm, 0.0214, 0.0018)
    b.p["zones"] = {"umschlag-mitte": ("front", 0.0, zm)}
    b.p["details"] = []
    b.p["bounds"] = ((-0.11, 0.11), (-0.12, 0.12), (-0.01, 0.16))
    return b


# ---------------------------------------------------------------- klassisch modelliert (Quad-Netz, quad.py)
def hoodie_quad(zip=False):
    t = Top(
        t=0.074, t_top=0.01, drape_frames=8, hook_y=-0.115, shoulder_drop=0.55, hem=-0.675,
        neck_w=0.074, neck_df=0.06 if zip else 0.075, neck_db=0.024, arm_z=-0.225, arm_extra=-0.03,
        sleeve=[(0.266, -0.004, -0.245), (0.277, -0.008, -0.35), (0.284, -0.01, -0.49), (0.288, -0.012, -0.635)],
        sleeve_r=[0.058, 0.056, 0.052, 0.049], sleeve_y=0.6, cuff=0.068, cuff_r=0.042, stau=0.0025,
        band=0.062, band_w=0.018, folds=0.0,
        fold_lines=[(0.16, -0.07, 0.19, 0.008), (0.075, -0.2, 0.085, 0.0055)],
        hood=dict(ce=(0.0, 0.016, -0.005), R=(0.122, 0.108, 0.138), crown=(1.25, 2.4), phi0=50, em=10, tb=0.5, flach=0.25, flare=0.06, liegen=1.0, liegen_t=(0.25, 0.75), liegen_abstand=0.006),
        pocket=dict(z0=-0.588, z1=-0.40, wb=0.182, wt=0.134, hs=0.044),
        stepp_armloch=True, kordel_z=-0.33, zip=zip, abd_max=5.0, tiefe_faktor=0.8,
        naht={"stepp": [0.0035, -1], "saum": [0.015, -1, 0, 0], "tasche": [0.0022, 0.0075, 0, 0]},
        zones={
            "brust-mitte": ("front", 0.0, -0.218),
            "brust-links": ("front", 0.11, -0.17),
            "brust-rechts": ("front", -0.11, -0.17),
            "ruecken-oben": ("back", 0.0, -0.13),
            "ruecken-mitte": ("back", 0.0, -0.36),
            "ruecken-vertikal": ("back", 0.0, -0.36, -90),
            "ruecken-vertikal-neben": ("back", -0.078, -0.36, -90),
            "brust-mitte-unten": ("front", 0.0, -0.32),
            "nacken": ("back", 0.0, -0.17),
        },
        details=[] if zip else ["kordeln"],
    )
    t.quad = True
    return t


def tshirt_oversize_quad():
    t = Top(
        w=0.25, t=0.05, t_top=0.012, hem=-0.93, top=0.004, shoulder_drop=0.24, neck_x=0.075,
        neck_w=0.108, neck_df=0.085, neck_db=0.024, arm_z=-0.3, arm_extra=-0.03, collar_h=0.03, collar_up=0.45,
        sleeve=[(0.288, -0.004, -0.317), (0.322, -0.006, -0.44)],
        sleeve_r=[0.073, 0.071], sleeve_y=0.52, sleeve_fit=0.6, drape_frames=6, folds=0.0,
        fold_lines=[(0.2, -0.3, 0.13, 0.009), (0.075, -0.2, 0.06, 0.007), (0.215, -0.5, 0.222, 0.006)],
        saum_stepp=True, stepp_armloch=True,
        # Oversize: weicher Jersey mit mehr Zugabe -> weiche Längsfalten im Fall
        # Katalog: klare T-Form, Ärmel stehen weit ab, Schulter fast waagerecht; flach hängendes Profil
        weite=0.05, biege=0.3, abd_min=15.0, abd_max=16.0, tiefe_faktor=0.7,
        naht={"stepp": [0.0035, -1], "saum": [0.022, 0.028, 0, 0], "tasche": [-1, -1, 0, 0]},
        zones={
            "brust-mitte": ("front", 0.0, -0.23),
            "brust-links": ("front", 0.125, -0.195),
            "brust-rechts": ("front", -0.125, -0.195),
            "ruecken-oben": ("back", 0.0, -0.145),
            "ruecken-mitte": ("back", 0.0, -0.33),
            "nacken": ("back", 0.0, -0.06),
            "brust-mitte-unten": ("front", 0.0, -0.31),
        },
        details=[],
    )
    t.quad = True
    return t


ZONEN_SHIRT = {
    "brust-mitte": ("front", 0.0, -0.2),
    "brust-links": ("front", 0.115, -0.16),
    "brust-rechts": ("front", -0.115, -0.16),
    "ruecken-oben": ("back", 0.0, -0.145),
    "ruecken-mitte": ("back", 0.0, -0.3),
    "ruecken-vertikal": ("back", 0.0, -0.36, -90),
    "ruecken-vertikal-neben": ("back", -0.078, -0.36, -90),
    "brust-mitte-unten": ("front", 0.0, -0.31),
    "nacken": ("back", 0.0, -0.06),
}


def quad_top(**kw):
    """Quad-Oberteil mit gemeinsamen Vorgaben; kw überschreibt."""
    base = dict(t_top=0.0, top=0.004, arm_extra=-0.03, drape_frames=6, folds=0.0, stepp_armloch=True, sleeve_fit=0.55,
                fold_lines=[(0.15, -0.07, 0.18, 0.007), (0.068, -0.18, 0.078, 0.0048)],
                zones=dict(ZONEN_SHIRT), details=[])
    base.update(kw)
    t = Top(**base)
    t.quad = True
    return t


def tshirt_quad():
    # Regular Fit: eingesetzte Ärmel, schräg nach unten, Rippkragen, Saum mit Steppnaht
    return quad_top(
        w=0.232, t=0.046, hem=-0.72, shoulder_drop=0.40, neck_x=0.07,
        neck_w=0.078, neck_df=0.068, neck_db=0.02, arm_z=-0.205, collar_h=0.016,
        sleeve=[(0.262, -0.004, -0.222), (0.296, -0.005, -0.33)], sleeve_r=[0.064, 0.06], sleeve_y=0.52,
        saum_stepp=True, naht={"stepp": [0.0035, -1], "saum": [0.02, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def langarm_quad():
    # B&C Langarm (Katalogfoto: Rippkragen, Rippbündchen an Ärmel und Saum)
    return quad_top(
        w=0.235, t=0.048, hem=-0.70, shoulder_drop=0.45, neck_x=0.07,
        neck_w=0.078, neck_df=0.07, neck_db=0.02, arm_z=-0.215, collar_h=0.018,
        sleeve=[(0.266, -0.004, -0.235), (0.278, -0.008, -0.34), (0.285, -0.01, -0.47), (0.289, -0.012, -0.59)],
        sleeve_r=[0.066, 0.062, 0.057, 0.052], sleeve_y=0.55, cuff=0.055, cuff_r=0.04,
        band=0.055, band_w=0.014,
        naht={"stepp": [0.0035, -1], "saum": [0.015, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def langarm_tailliert_quad():
    return quad_top(
        w=0.205, t=0.042, hem=-0.70, shoulder_drop=0.42, neck_x=0.065,
        neck_w=0.072, neck_df=0.07, neck_db=0.02, arm_z=-0.2, collar_h=0.014,
        sleeve=[(0.236, -0.004, -0.235), (0.248, -0.008, -0.35), (0.255, -0.01, -0.49), (0.259, -0.012, -0.62)],
        sleeve_r=[0.056, 0.053, 0.048, 0.044], sleeve_y=0.55, saum_stepp=True,
        naht={"stepp": [0.0035, -1], "saum": [0.018, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def sweater_quad(oversize=False):
    if oversize:
        geo = dict(w=0.262, t=0.056, hem=-0.70, shoulder_drop=0.30, neck_x=0.075, neck_w=0.082, arm_z=-0.2,
                   sleeve=[(0.296, -0.004, -0.235), (0.312, -0.008, -0.34), (0.322, -0.01, -0.46), (0.328, -0.012, -0.57)],
                   sleeve_r=[0.078, 0.074, 0.068, 0.062], cuff=0.06, cuff_r=0.046, band=0.065, band_w=0.03)
    else:
        geo = dict(w=0.24, t=0.054, hem=-0.70, shoulder_drop=0.48, neck_x=0.07, neck_w=0.078, arm_z=-0.22,
                   sleeve=[(0.27, -0.004, -0.24), (0.281, -0.008, -0.34), (0.288, -0.01, -0.46), (0.292, -0.012, -0.585)],
                   sleeve_r=[0.068, 0.064, 0.059, 0.055], cuff=0.062, cuff_r=0.043, band=0.062, band_w=0.018)
    return quad_top(neck_df=0.07, neck_db=0.02, collar_h=0.02, sleeve_y=0.6, drape_frames=8,
                    naht={"stepp": [0.0035, -1], "saum": [0.015, -1, 0, 0], "tasche": [-1, -1, 0, 0]}, **geo)


def sportshirt_quad(lang=False):
    # eng, Raglanärmel, kleiner Rundhals
    sl = ([(0.238, -0.004, -0.235), (0.25, -0.008, -0.35), (0.256, -0.01, -0.49), (0.26, -0.012, -0.62)], [0.055, 0.051, 0.046, 0.041]) if lang \
        else ([(0.24, -0.004, -0.222), (0.272, -0.005, -0.31)], [0.058, 0.053])
    return quad_top(
        w=0.208, t=0.042, hem=-0.70, shoulder_drop=0.42, neck_x=0.065,
        neck_w=0.07, neck_df=0.062, neck_db=0.018, arm_z=-0.2, collar_h=0.012, raglan=True, stepp_armloch=False,
        sleeve=sl[0], sleeve_r=sl[1], sleeve_y=0.55, saum_stepp=True,
        naht={"stepp": [0.003, -1], "saum": [0.018, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def cropped_quad():
    # ärmellos, kastig, kurz (Katalog: Washed, breite Armausschnitte, Rippkragen)
    return quad_top(
        w=0.25, t=0.05, hem=-0.6, shoulder_drop=0.32, neck_x=0.075,
        neck_w=0.084, neck_df=0.07, neck_db=0.02, arm_z=-0.27, arm_extra=0.02, collar_h=0.018,
        aermellos=True, saum_stepp=True, sleeve=[(0.3, 0, -0.2)], sleeve_r=[0.07],
        naht={"stepp": [0.0035, -1], "saum": [0.012, 0.022, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def polo_quad():
    # Polo (Katalog Folien 18-20): Pikee, Polokragen mit Steg, Knopfleiste mit drei Knöpfen, kurze Ärmel mit Rippbündchen
    return quad_top(
        w=0.232, t=0.046, hem=-0.72, shoulder_drop=0.40, neck_x=0.07,
        neck_w=0.07, neck_df=0.03, neck_db=0.014, neck_exp=1.0, arm_z=-0.21,
        polokragen=dict(steg=0.026, fall=0.044, spitze=0.072), leiste=dict(w=0.0145, l=0.135),
        sleeve=[(0.262, -0.004, -0.222), (0.288, -0.005, -0.312)], sleeve_r=[0.064, 0.06], sleeve_y=0.52,
        cuff=0.022, cuff_r=0.058, saum_stepp=True, details=["knoepfe"],
        naht={"stepp": [0.003, -1], "saum": [0.02, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def halfzip_quad():
    # Half-Zip (Folie 10): Sweat, Stehkragen mit kurzem Reißverschluss, Rippbündchen an Ärmel und Saum
    return quad_top(
        w=0.24, t=0.054, hem=-0.70, shoulder_drop=0.48, neck_x=0.07, neck_w=0.074, neck_df=0.04, neck_db=0.016, neck_exp=1.0,
        arm_z=-0.22, stehkragen=dict(h=0.068, lean=0.012),
        sleeve=[(0.27, -0.004, -0.24), (0.281, -0.008, -0.34), (0.288, -0.01, -0.46), (0.292, -0.012, -0.585)],
        sleeve_r=[0.068, 0.064, 0.059, 0.055], cuff=0.062, cuff_r=0.043, band=0.062, band_w=0.018,
        sleeve_y=0.6, zip=dict(z0=-0.26), stepp_schulter=True,
        naht={"stepp": [0.0035, -1], "saum": [0.015, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


JACKEN_KAPUZE = dict(ce=(0.0, 0.0, -0.03), R=(0.128, 0.108, 0.125), crown=(1.25, 2.4), phi0=46, em=10, tb=0.5, flach=0.25,
                     flare=0.06, liegen=1.0, liegen_t=(0.25, 0.75), liegen_abstand=0.006)


def jacke_quad(**kw):
    """Jacken: weiter geschnitten, lange Ärmel mit Bündchen, Reißverschluss vorne (Band und Zähne dunkel)."""
    base = dict(
        w=0.255, t=0.056, hem=-0.72, shoulder_drop=0.42, neck_x=0.075, neck_w=0.078, neck_df=0.045, neck_db=0.018,
        neck_exp=1.0, arm_z=-0.24,
        sleeve=[(0.282, -0.004, -0.25), (0.293, -0.008, -0.36), (0.3, -0.01, -0.49), (0.304, -0.012, -0.615)],
        sleeve_r=[0.074, 0.071, 0.066, 0.061], cuff=0.04, cuff_r=0.047, sleeve_y=0.6, saum_stepp=True,
        stepp_schulter=True, zip=dict(metall=False, band=0.0115),
        fold_lines=[(0.16, -0.08, 0.19, 0.009), (0.07, -0.22, 0.08, 0.007)],
        naht={"stepp": [0.004, -1], "saum": [0.018, -1, 0, 0], "tasche": [0.003, 0.009, 0, 0]},
    )
    base.update(kw)
    return quad_top(**base)


def windbreaker_quad():
    # Windbreaker (Folie 27): Schlupfjacke mit halbem Reißverschluss, Kapuze, große Bauchtasche, Nylon
    return jacke_quad(hood=dict(JACKEN_KAPUZE), zip=dict(metall=False, band=0.0105, z0=-0.29), raglan=True, stepp_armloch=False,
                      pocket=dict(z0=-0.47, z1=-0.305, wb=0.215, wt=0.215, hs=0.0), stau=0.004)


def regenjacke_quad(kapuze=False):
    # Regenjacken (Folien 28/29): durchgehender Reißverschluss; mit Stehkragen und Schulterklappen oder mit Kapuze
    if kapuze:
        return jacke_quad(hem=-0.76, hood=dict(JACKEN_KAPUZE), stau=0.004)
    return jacke_quad(hem=-0.72, stehkragen=dict(h=0.075, lean=0.01), details=["schulterklappen"], stau=0.004)


def winterjacke_quad():
    # Winterjacke (Folie 30): Daunenjacke mit waagrechten Steppkammern, Kapuze, lang
    return jacke_quad(w=0.27, hem=-0.86, hood=dict(JACKEN_KAPUZE, R=(0.135, 0.115, 0.13)),
                      sleeve_r=[0.084, 0.081, 0.076, 0.07], cuff=0.035, cuff_r=0.05,
                      kammern=dict(h=0.105, amp=0.011), fold_lines=None)


def bomber_quad():
    # Bomberjacke (Folie 31): Rippkragen, Rippbündchen an Ärmeln und Saum, durchgehender Reißverschluss
    return jacke_quad(hem=-0.66, band=0.065, band_w=0.022, cuff=0.07, cuff_r=0.043,
                      stehkragen=dict(h=0.05, lean=0.008, rippe=True), zip=dict(metall=True, band=0.011), stau=0.005)


def muskelshirt_quad():
    return quad_top(
        w=0.2, t=0.042, hem=-0.70, shoulder_drop=0.30, neck_x=0.06,
        neck_w=0.068, neck_df=0.085, neck_db=0.03, arm_z=-0.29, arm_extra=0.035, collar_h=0.01, arm_hw_fill=0.13,
        aermellos=True, saum_stepp=True, sleeve=[(0.25, 0, -0.2)], sleeve_r=[0.06],
        naht={"stepp": [0.003, -1], "saum": [0.009, -1, 0, 0], "tasche": [-1, -1, 0, 0]},
    )


def cap_flach():
    c = cap_gebogen()
    c.curved = False
    c.p.update(bend=0.35, tilt=0.06)
    return c


BASES = {
    "tshirt": tshirt_quad,
    "langarm": langarm_quad,
    "langarm-tailliert": langarm_tailliert_quad,
    "sweater": sweater_quad,
    "sweater-oversize": lambda: sweater_quad(oversize=True),
    "sportshirt-eng": sportshirt_quad,
    "sportshirt-langarm-eng": lambda: sportshirt_quad(lang=True),
    "cropped-shirt": cropped_quad,
    "muskelshirt": muskelshirt_quad,
    "cap-flach": cap_flach,
    "hoodie": hoodie_quad,
    "zip-hoodie": lambda: hoodie_quad(zip=True),
    "tshirt-oversize": tshirt_oversize_quad,
    "polo": polo_quad,
    "half-zip": halfzip_quad,
    "windbreaker": windbreaker_quad,
    "regenjacke-kragen": regenjacke_quad,
    "regenjacke-kapuze": lambda: regenjacke_quad(kapuze=True),
    "winterjacke": winterjacke_quad,
    "bomberjacke": bomber_quad,
    "cap-gebogen": cap_gebogen,
    "beanie": beanie,
}


# Füllung wie ein Ghost-Mannequin: Volumen eines kräftigen Mannes (1,90 m, 90 kg), ohne sichtbaren Körper.
# Halbe Rumpftiefe je Schnitt; eng anliegende Schnitte etwas flacher, Oversize etwas tiefer.
FUELLUNG = {
    "tshirt": 0.12, "langarm": 0.12, "langarm-tailliert": 0.11, "sweater": 0.122, "sweater-oversize": 0.128,
    "sportshirt-eng": 0.11, "sportshirt-langarm-eng": 0.11, "cropped-shirt": 0.118, "muskelshirt": 0.112,
    "hoodie": 0.124, "zip-hoodie": 0.124, "tshirt-oversize": 0.125, "polo": 0.118, "half-zip": 0.122,
    "windbreaker": 0.132, "regenjacke-kragen": 0.13, "regenjacke-kapuze": 0.13, "winterjacke": 0.145, "bomberjacke": 0.13,
}


def fuellen(b, tiefe):
    """Rumpf rund und tief statt flach am Bügel, Ärmel rund gefüllt, nur weiche Falten."""
    p = b.p
    if p.get("fill"):
        return
    p["fill"] = True
    p["t"] = tiefe
    p["t_top"] = 0.0
    p.setdefault("shoulder_round", 0.1)
    p.setdefault("arm_band", 0.15)
    # Armloch sitzt seitlich; Brust und Rücken laufen vor und hinter dem Arm weiter
    p["arm_hw"] = p.get("arm_hw_fill", 0.08)
    p["sleeve_y"] = 0.9
    p["sleeve_r"] = [r * 1.12 for r in p["sleeve_r"]]
    if p.get("cuff_r"):
        p["cuff_r"] = p["cuff_r"] * 1.08
    p["drape_frames"] = 1
    # Falten wie im Katalog: Zugfalten schräg von der Achsel zur Brust, weiche Wellen über dem Saum
    w = p.get("w", 0.23)
    z_a = p.get("arm_z", -0.24)
    zug = [(w - 0.02, z_a + 0.01, w * 0.35, 0.012, 0.26), (w - 0.03, z_a - 0.05, w * 0.55, 0.009, 0.3)]
    # senkrechte Hängefalten wie im Katalogbild: von unter der Achsel und der Brust bis zum Saum
    haenge = [(w * 0.82, z_a - 0.04, w * 0.9, 0.0068), (w * 0.5, z_a - 0.12, w * 0.56, 0.0058), (w * 0.2, z_a - 0.2, w * 0.24, 0.005)]
    p["fold_lines"] = list(p.get("fold_lines") or []) + zug + haenge
    if p.get("band", 0) > 0:
        p.setdefault("bausch", 0.014)
    else:
        p.setdefault("ausstellen", 0.03)


# Kleidung wird auf die unsichtbare Körperform gelegt (Stoffsimulation) statt mit Formel-Falten gebaut
KOERPER = True


def auf_koerper(b, tiefe):
    """Ärmel entlang der Armachse der Körperform, Rumpf etwas größer als der Körper.
    Falten und Fülle entstehen danach in der Simulation (build_base.drape_koerper)."""
    import koerper

    p = b.p
    p["koerper"] = True
    p["fold_lines"] = []
    p["folds"] = 0.0
    p.pop("bausch", None)
    p.pop("ausstellen", None)
    p["t"] = max(tiefe + 0.03, 0.158)
    p["w"] = max(p.get("w", 0.225), 0.232)
    if p.get("aermellos"):
        return
    # Arme so weit abspreizen, dass der Arm vollständig durch das Armloch des Schnitts geht
    p["arm_hw"] = max(p.get("arm_hw", 0.08), 0.1)
    def noetig(abd):
        arm0 = koerper.arm_achse(abd)
        seg0 = np.linalg.norm(np.diff(arm0, axis=0), axis=1)
        kn0 = np.concatenate([[0], np.cumsum(seg0)])
        sx = float(np.interp(p["w"], arm0[:, 0], kn0))
        zc = float(np.interp(sx, kn0, arm0[:, 2]))
        rc = float(np.interp(sx, kn0, koerper.ARM_R)) + 0.012
        return zc - rc - 0.012

    # Katalog: Ärmel hängen parallel zum Rumpf (Umriss ab Brusthöhe senkrecht). Höchstens 2° abspreizen,
    # sonst das Armloch tiefer setzen.
    # Kurze Ärmel (Oversize-Tee) dürfen weiter abstehen, sonst säße das Armloch viel zu tief.
    abd_max = float(p.get("abd_max", 2.0))
    abd = None
    for a in np.arange(float(p.get("abd_min", 0.0)), abd_max + 0.5, 1.0):
        if noetig(a) >= p["arm_z"]:
            abd = float(a)
            break
    if abd is None:
        abd = abd_max
        p["arm_z"] = noetig(abd)
    p["arm_abd"] = float(abd)
    # Ärmelende wie im Schnitt (Höhe des letzten Stützpunkts), Lage entlang des Arms
    z_end = p["sleeve"][-1][2]
    r_end = p["sleeve_r"][-1]
    arm = koerper.arm_achse(p["arm_abd"])
    seg = np.linalg.norm(np.diff(arm, axis=0), axis=1)
    knots = np.concatenate([[0], np.cumsum(seg)])
    # Bogenlänge, bei der die Armachse die Endhöhe erreicht
    zs = arm[:, 2]
    s_end = float(np.interp(-z_end, -zs, knots))
    s0 = float(np.interp(-(p["arm_z"] - 0.02), -zs, knots))
    n = 4 if s_end - s0 > 0.3 else 2
    ss = np.linspace(s0 + (s_end - s0) / n, s_end, n)
    pts = [tuple(float(np.interp(sv, knots, arm[:, j])) for j in range(3)) for sv in ss]
    r_arm = np.interp(ss, knots, koerper.ARM_R)
    r_orig = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(p["sleeve_r"])), p["sleeve_r"])
    p["sleeve"] = pts
    p["sleeve_r"] = [float(max(ro, ra + 0.016)) for ro, ra in zip(r_orig, r_arm)]
    p["sleeve_y"] = 0.92
    if p.get("cuff"):
        p["cuff_r"] = float(max(p.get("cuff_r", r_end), float(np.interp(s_end, knots, koerper.ARM_R)) + 0.008))


def get(name):
    b = BASES[name]()
    if name in FUELLUNG and getattr(b, "quad", False):
        fuellen(b, FUELLUNG[name])
        if KOERPER:
            auf_koerper(b, FUELLUNG[name])
    if not hasattr(b, "bounds"):
        b.bounds = b.p.get("bounds", ((-0.48, 0.48), (-0.12, 0.12), (-0.80, 0.2)))
    return b
