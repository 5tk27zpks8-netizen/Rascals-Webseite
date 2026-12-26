"""Prozedurale, kachelbare Stoffkarten je Stoffart.

Aufruf: python3 fabrics.py OUTDIR [META_JSON]   |   nur ein Stoff: python3 fabrics.py OUTDIR --nur strick
Ausgabe je Stoff: <stoff>-n.webp (Normal, OpenGL/+Y), <stoff>-orm.webp (R=Mikro-AO, G=Rauheit, B=Farbschwankung)
sowie rippe-n.webp (Bündchen) und stoffe.json (Kachelgröße in Metern, Glanz, Sheen).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

RNG = np.random.default_rng(7)


def fnoise(n, lo, hi, seed=0):
    """Kachelbares Bandpass-Rauschen (FFT), Frequenzen lo..hi in Zyklen je Kachel, Ergebnis -1..1."""
    r = np.random.default_rng(seed).standard_normal((n, n))
    F = np.fft.fft2(r)
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n
    f = np.sqrt(fx * fx + fy * fy)
    band = np.exp(-((f - (lo + hi) / 2) / max((hi - lo) / 2, 1e-3)) ** 2)
    out = np.real(np.fft.ifft2(F * band))
    out /= np.abs(out).max() + 1e-9
    return out


def knit(n, wales, courses, leg=0.2, seed=0):
    """Rechts-Maschenbild (V-Maschen) als Höhenfeld 0..1."""
    v, u = np.mgrid[0:n, 0:n] / n
    cu = (u * wales) % 1.0
    cv = (v * courses) % 1.0
    # Maschen versetzen leicht zufällig je Reihe -> natürlicher
    jit = fnoise(n, 2, 6, seed) * 0.04
    cu = (cu + jit) % 1.0
    h = np.zeros_like(u)
    for side in (-1, 1):
        # Schenkel von außen oben zur Mitte unten
        x0, y0 = 0.5 + side * 0.42, 0.0
        x1, y1 = 0.5 + side * 0.06, 1.0
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((cu - x0) * dx + (cv - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(cu - (x0 + t * dx), cv - (y0 + t * dy))
        h = np.maximum(h, np.exp(-(d / leg) ** 2) * (0.75 + 0.25 * np.sin(np.pi * t)))
    return h


def knit_v(n, wales, courses, seed=0, aspekt=0.8):
    """Rechts-Maschen als V-Paare (Spitze nach unten), jeder Schenkel ein gedrehtes Garn (zwei Fäden, schräge
    Drehung), die Schenkel greifen in die Masche darüber; Lage, Neigung und Dicke je Masche zufällig versetzt.
    Rückgabe: Höhe 0..1 und Melange je Masche (-1..1). aspekt = Maschenhöhe / Maschenbreite am Modell."""
    rng = np.random.default_rng(seed)
    v, u = np.mgrid[0:n, 0:n] / n
    U, Vv = u * wales, v * courses
    H = np.zeros((n, n))
    M = np.zeros((n, n))
    jx = rng.uniform(-0.06, 0.06, (courses, wales))
    jy = rng.uniform(-0.06, 0.06, (courses, wales))
    kipp = rng.uniform(-0.05, 0.05, (courses, wales, 2))
    dick = rng.uniform(0.88, 1.12, (courses, wales, 2))
    hell = rng.normal(0, 1, (courses, wales))
    for j in range(courses):
        for i in range(wales):
            # Zellkoordinaten um die Maschenmitte, kachelbar
            cu = (U - i - 0.5 + wales / 2) % wales - wales / 2
            cv = (Vv - j - 0.5 + courses / 2) % courses - courses / 2
            near = (np.abs(cu) < 1.2) & (np.abs(cv) < 1.4)
            if not near.any():
                continue
            for k, side in enumerate((-1, 1)):
                # Schenkel von außen oben (greift in die Masche darüber) zur Mitte unten
                x0, y0 = side * (0.36 + kipp[j, i, k]) + jx[j, i], -0.62 + jy[j, i]
                x1, y1 = side * 0.07 + jx[j, i], 0.42 + jy[j, i]
                dx, dy = x1 - x0, (y1 - y0) * aspekt
                L2 = dx * dx + dy * dy
                px, py = cu[near] - x0, (cv[near] - y0) * aspekt
                t = np.clip((px * dx + py * dy) / L2, 0, 1)
                ex, ey = px - t * dx, py - t * dy
                d = np.hypot(ex, ey)
                quer = (ex * dy - ey * dx) / np.sqrt(L2)          # vorzeichenbehaftet quer zum Schenkel
                r = 0.19 * dick[j, i, k]
                prof = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
                # zwei Fäden, schräg gedreht (S-Drehung), dazu der Schenkel in der Mitte am höchsten
                drall = 0.84 + 0.16 * np.sin(2 * np.pi * (t * np.sqrt(L2) / 0.17 + quer / r * 0.9))
                h = prof * drall * (0.78 + 0.22 * np.sin(np.pi * t))
                cur = H[near]
                upd = h > cur
                cur[upd] = h[upd]
                H[near] = cur
                mm = M[near]
                mm[upd] = hell[j, i]
                M[near] = mm
    M = M / (np.abs(M).max() + 1e-9)
    return H, M


def to_normal(h, strength):
    gy, gx = np.gradient(h)
    # Bildzeilen laufen nach unten, UV v nach oben -> gy umdrehen
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / L, ny / L, nz / L], -1) * 0.5 + 0.5
    return Image.fromarray((rgb * 255).clip(0, 255).astype(np.uint8))


def orm(ao, rough, var):
    a = np.stack([ao, rough, var * 0.5 + 0.5], -1)
    return Image.fromarray((a * 255).clip(0, 255).astype(np.uint8))


def wrap_blur(img, k):
    F = np.fft.fft2(img)
    n = img.shape[0]
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    return np.real(np.fft.ifft2(F * np.exp(-(fx * fx + fy * fy) * (k * np.pi) ** 2 * 2)))


def fabric(name):
    n = 512
    if name in ("jersey", "sweat"):
        h = knit(n, 24, 32, 0.2, 1)
        fuzz = fnoise(n, 60, 200, 2) * (0.12 if name == "sweat" else 0.06)
        H = h + fuzz
        return H, 9.0, 0.92, fnoise(n, 2, 8, 3) * 0.05, 0.016
    if name.startswith("washed"):
        n = 1024
        h = knit(n, 150, 200, 0.2, 4)
        H = h + fnoise(n, 200, 400, 5) * 0.08
        # gewaschen: fleckige Aufhellung + helle Knitterlinien
        mott = fnoise(n, 3, 10, 6) * 0.6 + fnoise(n, 10, 30, 7) * 0.4
        streak = np.abs(fnoise(n, 4, 12, 8))
        streak = np.exp(-(streak / 0.06) ** 2) * 0.6
        var = np.clip(mott * 0.55 + streak, -1, 1)
        return H, 7.0, 0.95, var, 0.12
    if name == "fleece":
        H = fnoise(n, 40, 160, 9) * 0.6 + fnoise(n, 8, 30, 10) * 0.4
        return H, 5.0, 0.97, fnoise(n, 3, 10, 11) * 0.06, 0.04
    if name == "frottee":
        pts = np.zeros((n, n))
        idx = RNG.integers(0, n, (2600, 2))
        pts[idx[:, 0], idx[:, 1]] = 1
        H = wrap_blur(pts, 2.2)
        H = H / H.max()
        return H, 10.0, 0.98, fnoise(n, 3, 10, 12) * 0.04, 0.03
    if name == "twill":
        v, u = np.mgrid[0:n, 0:n] / n
        H = 0.5 + 0.5 * np.sin(2 * np.pi * (u * 40 + v * 40)) + fnoise(n, 30, 120, 13) * 0.25
        return H, 5.0, 0.86, fnoise(n, 2, 8, 14) * 0.05, 0.02
    if name == "strick":
        # V-Paare mit Garndrehung, feiner Flaum; Melange je Masche und je Faser (ORM B)
        h, mel = knit_v(n, 8, 10, 15)
        H = h + fnoise(n, 90, 240, 16) * 0.07
        var = np.clip(mel * 0.55 + fnoise(n, 60, 200, 17) * 0.45, -1, 1)
        return H, 12.0, 0.95, var, 0.05
    if name in ("nylon", "steppstoff"):
        v, u = np.mgrid[0:n, 0:n] / n
        grid = np.maximum(np.exp(-(((u * 6) % 1 - 0.5) / 0.03) ** 2), np.exp(-(((v * 6) % 1 - 0.5) / 0.03) ** 2))
        plain = 0.5 + 0.5 * np.sin(2 * np.pi * u * 120) * np.sin(2 * np.pi * v * 120)
        H = grid * 0.5 + plain * 0.15 + fnoise(n, 60, 200, 18) * 0.05
        return H, 4.0, 0.42 if name == "nylon" else 0.5, fnoise(n, 2, 6, 19) * 0.03, 0.03
    if name == "leder":
        cells = fnoise(n, 30, 60, 20)
        H = np.abs(cells) ** 0.6
        return H, 6.0, 0.55, fnoise(n, 2, 8, 21) * 0.06, 0.06
    if name == "gummi":
        H = fnoise(n, 20, 80, 22) * 0.2
        return H, 2.0, 0.62, fnoise(n, 2, 6, 23) * 0.02, 0.06
    raise KeyError(name)


SHEEN = {"jersey": 0.35, "sweat": 0.55, "fleece": 0.8, "frottee": 0.7, "twill": 0.25, "washed-navy": 0.35, "washed-schwarz": 0.35,
         "strick": 0.8, "nylon": 0.1, "steppstoff": 0.15, "leder": 0.05, "gummi": 0.0}


# Zusatzwerte je Stoff (garmentMaterial.ts, optional), gegen Katalog Folie 41/42 gemessen (Mittel, Streuung):
# Strick mit dunklen Fugen (Vertex-Verdeckung) und Maschenbild in der Helligkeit, Flaum-Schimmer nur auf den
# Rippenrücken, wenig Glanz und kein Glanzsaum an streifenden Flanken, Garnmelange; Grundfarbe dafür heller
EXTRA = {"strick": {"ton": 4.0, "sheenTon": 0.22, "meliert": 0.22, "fuge": 1.0, "spiegel": 0.6, "rauMin": 0.92,
                    "kanteMatt": 0.8, "masche": 1.0, "relief": 1.4}}


def main(out):
    os.makedirs(out, exist_ok=True)
    meta = {}
    for name in SHEEN:
        H, strength, rough, var, tile = fabric(name)
        H = (H - H.min()) / (H.max() - H.min() + 1e-9)
        n = H.shape[0]
        to_normal(H, strength * n / 512).save(os.path.join(out, f"{name}-n.webp"), quality=88)
        ao = 0.72 + 0.28 * H
        r = np.clip(rough + (0.5 - H) * 0.06, 0, 1)
        orm(ao, r, var).save(os.path.join(out, f"{name}-orm.webp"), quality=90)
        meta[name] = {"tile": tile, "roughness": rough, "sheen": SHEEN[name], **EXTRA.get(name, {})}
        print(f"{name:15s} {n}px Kachel {tile * 100:.1f} cm Rauheit {rough}")
    # Bündchen-Rippe: senkrechte Rippen 2,5 mm (Kachel 2 cm, 8 Rippen)
    n = 512
    v, u = np.mgrid[0:n, 0:n] / n
    rib = np.abs(np.sin(np.pi * u * 8)) ** 0.7 + knit(n, 16, 24, 0.22, 30) * 0.25
    rib = (rib - rib.min()) / (rib.max() - rib.min())
    to_normal(rib, 16.0).save(os.path.join(out, "rippe-n.webp"), quality=88)
    meta["_rippe"] = {"tile": 0.02}
    meta_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(out, "stoffe.json")
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=1)
    print("rippe-n.webp, stoffe.json")


def nur(out, name):
    """Nur die Karten eines Stoffs neu schreiben (stoffe.json bleibt unverändert)."""
    H, strength, rough, var, tile = fabric(name)
    H = (H - H.min()) / (H.max() - H.min() + 1e-9)
    n = H.shape[0]
    to_normal(H, strength * n / 512).save(os.path.join(out, f"{name}-n.webp"), quality=90)
    orm(0.72 + 0.28 * H, np.clip(rough + (0.5 - H) * 0.06, 0, 1), var).save(os.path.join(out, f"{name}-orm.webp"), quality=92)
    print(f"{name}: Karten neu ({n}px, Kachel {tile * 100:.1f} cm)")


if __name__ == "__main__":
    if "--nur" in sys.argv:
        nur(sys.argv[1], sys.argv[sys.argv.index("--nur") + 1])
    else:
        main(sys.argv[1])
