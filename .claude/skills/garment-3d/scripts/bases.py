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
        return t

    def wz(self, z):
        p = self.p
        w = p["w"] + 0.0 * z
        if p["band"] > 0:
            w = w - p["band_w"] * smoothstep(p["hem"] + p["band"] + 0.008, p["hem"] + p["band"] - 0.004, z)
        return w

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
            parts["pocket"] = np.maximum(np.maximum(np.abs(x) - wq, np.abs(z - zc) - hz), np.abs(y - (yf + 0.002)) - 0.0045)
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
            o = np.maximum(np.maximum(pl, cyl), q["sleeves"] - q["torso"])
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
        if p["band"] > 0:
            rib = np.maximum(rib, smoothstep(p["hem"] + p["band"] + 0.002, p["hem"] + p["band"] - 0.002, z))
            seam = np.maximum(seam, gauss(z - (p["hem"] + p["band"]), 0.003))
        else:
            seam = np.maximum(seam, 0.7 * gauss(z - (p["hem"] + 0.022), 0.0022))
            if p.get("hem_double"):
                seam = np.maximum(seam, 0.7 * gauss(z - (p["hem"] + 0.029), 0.0018))
        for pts, _ in self.sleeves():
            a = np.array(pts[-1])
            b = np.array(pts[-2])
            dvec = (a - b) / np.linalg.norm(a - b)
            along = -plane(P, a, dvec)  # Abstand vom Ärmelende nach innen
            near = length(x - a[0], y - a[1], z - a[2]) < 0.2
            if p["cuff"] > 0:
                rib = np.maximum(rib, near * smoothstep(p["cuff"] + 0.004, p["cuff"] - 0.002, along))
                seam = np.maximum(seam, near * gauss(along - p["cuff"], 0.003))
            else:
                seam = np.maximum(seam, near * 0.7 * gauss(along - 0.022, 0.0025))
        # Armloch: dort, wo Ärmel und Rumpf ineinander laufen (nur oben)
        arm = gauss(q["sleeves"] - q["torso"], 0.004) * smoothstep(-0.22, -0.12, z)
        seam = np.maximum(seam, arm)
        # Schulternaht
        ax = np.abs(x)
        seam = np.maximum(seam, gauss(y - 0.0, 0.003) * smoothstep(p["neck_x"] + 0.02, p["neck_x"] + 0.05, ax) * (z > self.S(x) - 0.03) * (ax < p["sleeve"][0][0] - 0.005))
        if "hood" in q:
            seam = np.maximum(seam, gauss(x, 0.0025) * (y > 0.01) * (z > p["hood"]["c"][2] - p["hood"]["r"][2] * 0.85))
        if "pocket" in q:
            seam = np.maximum(seam, gauss(q["pocket"] - 0.0, 0.0022) * (y < 0))
            # Steppnaht innen, an den schrägen Eingriffen etwas tiefer (Öffnung)
            k = p["pocket"]
            side = np.clip((np.abs(x) - (k["wt"] - 0.035)) / 0.04, 0, 1) * smoothstep(k["z0"] + 0.05, k["z0"] + 0.09, z)
            seam = np.maximum(seam, 0.75 * gauss(q["pocket"] + 0.007, 0.0016) * (y < 0) * (1 - side))
            seam = np.maximum(seam, side * gauss(q["pocket"] + 0.0035, 0.004) * (y < 0))
        if p["neck"]:
            n = p["neck"]
            dn = ellipsoid(P, n["c"], n["r"])
            rib = np.maximum(rib, p.get("neck_rib", 0.0) * smoothstep(0.022, 0.012, dn))
            seam = np.maximum(seam, gauss(dn - p.get("neck_seam", 0.012), 0.0025))
        if "collar" in q:
            rib = np.maximum(rib, smoothstep(0.006, 0.0, q["collar"]))
        return np.clip(rib, 0, 1), np.clip(seam, 0, 1)


def hoodie(zip=False):
    return Top(
        t=0.046, drape_frames=8, hook_y=-0.042,
        sleeve=[(0.212, -0.006, -0.088), (0.262, -0.016, -0.33), (0.279, -0.02, -0.592)],
        sleeve_r=[0.074, 0.062, 0.053], sleeve_y=0.62, sleeve_k=0.008,
        band=0.062, band_w=0.018, cuff=0.065, cuff_r=0.046,
        hood=dict(c=(0.0, 0.026, -0.04), r=(0.128, 0.046, 0.125)),
        neck=dict(c=(0.0, -0.05, -0.022), r=(0.056, 0.056, 0.094)),
        neck_seam=0.014,
        pocket=None if zip else dict(z0=-0.585, z1=-0.395, wb=0.165, wt=0.125),
        zip=zip,
        zones={
            "brust-mitte": ("front", 0.0, -0.218),
            "brust-links": ("front", 0.11, -0.17),
            "brust-rechts": ("front", -0.11, -0.17),
            "ruecken-oben": ("back", 0.0, -0.2),
            "ruecken-mitte": ("back", 0.0, -0.36),
            "ruecken-vertikal": ("back", 0.0, -0.36),
            "nacken": ("back", 0.0, -0.17),
        },
        details=["kordeln"],
    )


def tshirt_oversize():
    return Top(
        w=0.262, t=0.036, hem=-0.78, top=0.004, shoulder_drop=0.34, neck_x=0.075,
        sleeve=[(0.235, 0.0, -0.075), (0.295, -0.004, -0.25), (0.33, -0.005, -0.40)],
        sleeve_r=[0.098, 0.092, 0.086], sleeve_y=0.42, sleeve_k=0.01, drape_frames=6,
        neck=dict(c=(0.0, -0.035, 0.012), r=(0.082, 0.07, 0.075)), neck_rib=0.0, neck_seam=0.0,
        collar=dict(c=(0.0, 0.0, -0.022), rx=0.088, ry=0.034, tilt=0.55, rad=0.0085), hem_double=True,
        folds=0.0014,
        zones={
            "brust-mitte": ("front", 0.0, -0.2),
            "brust-links": ("front", 0.125, -0.165),
            "brust-rechts": ("front", -0.125, -0.165),
            "ruecken-oben": ("back", 0.0, -0.165),
            "ruecken-mitte": ("back", 0.0, -0.315),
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
        self.p = dict(rx=0.092, ry=0.102, h=0.092, front=0.006, pw=2.3, bend=3.0 if curved else 0.35, brim=0.074, tilt=0.16 if curved else 0.06)
        self.p.update(kw)

    def zcut(self, x, y):
        return -self.p["bend"] * x * x * smoothstep(0.03, -0.045, y)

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
        c = np.maximum(self.crown(P), self.zcut(x, y) - z)
        btn = ellipsoid(P, (0, 0.0, self.p["h"] + 0.0005), (0.0085, 0.0085, 0.0058))
        return np.minimum(c, btn)

    def openings(self, P):
        x, y, z = P
        inner = np.sqrt((x / (self.p["rx"] * 0.995)) ** 2 + (y / (self.p["ry"] * 0.995)) ** 2) - 1
        bottom = np.maximum(z - self.zcut(x, y), inner * 0.05)
        arch = ellipsoid(P, (0, 0.1, 0.0), (0.03, 0.05, 0.028))
        return {"boden": bottom, "verschluss": arch}

    def masks(self, P):
        x, y, z = P
        p = self.p
        # Paneelnähte und Ösen rechnet der Shader exakt aus der Position (scharf, unabhängig vom Netz)
        seam = np.zeros_like(x)
        # Steppnaht unten an der Krone
        seam = np.maximum(seam, 0.8 * gauss(z - self.zcut(x, y) - 0.006, 0.0012))
        return np.zeros_like(x), np.clip(seam, 0, 1)

    def brim_mesh(self, n_phi=96, n_r=20):
        p = self.p
        phim = np.radians(70)
        verts, seam = [], []
        for i in range(n_phi + 1):
            phi = -phim + 2 * phim * i / n_phi
            ix, iy = p["rx"] * 0.995 * np.sin(phi), -p["ry"] * 0.995 * np.cos(phi)
            nx, ny = np.sin(phi) / p["rx"], -np.cos(phi) / p["ry"]
            nl = np.hypot(nx, ny)
            nx, ny = nx / nl, ny / nl
            L = p["brim"] * np.cos(phi / phim * np.pi / 2) ** 0.55 + 0.0005
            for j in range(n_r + 1):
                t = j / n_r
                x, y = ix + nx * L * t, iy + ny * L * t
                z = float(self.zcut(np.array(x), np.array(y))) - p["tilt"] * L * t * t * 0.6 - p["bend"] * 0.35 * (x * x - ix * ix) * (1 if self.curved else 0)
                verts.append((x, y, z + 0.0016))
                dist_out = (1 - t) * L
                seam.append(float(np.clip(sum(np.exp(-((dist_out - 0.0065 * k) / 0.0009) ** 2) for k in range(1, 5)), 0, 1) * 0.55))
        faces = []
        for i in range(n_phi):
            for j in range(n_r):
                a = i * (n_r + 1) + j
                faces.append((a, a + 1, a + n_r + 2, a + n_r + 1))
        return np.array(verts), faces, np.array(seam)


def cap_gebogen():
    c = Cap(curved=True)
    c.p["zones"] = {"front-mitte": ("front", 0.0, 0.046), "ruecken-oben": ("back", 0.0, 0.05), "seite-links": ("left", 0.0, 0.05)}
    c.p["details"] = ["schirm", "schweissband", "riemen"]
    c.p["bounds"] = ((-0.11, 0.11), (-0.12, 0.12), (-0.04, 0.12))
    return c


BASES = {
    "hoodie": hoodie,
    "zip-hoodie": lambda: hoodie(zip=True),
    "tshirt-oversize": tshirt_oversize,
    "cap-gebogen": cap_gebogen,
}


def get(name):
    b = BASES[name]()
    if not hasattr(b, "bounds"):
        b.bounds = b.p.get("bounds", ((-0.48, 0.48), (-0.12, 0.12), (-0.80, 0.2)))
    return b
