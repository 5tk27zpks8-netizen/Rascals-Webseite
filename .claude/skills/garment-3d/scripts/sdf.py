"""Signed-distance-Bausteine (numpy, vektorisiert). Koordinaten wie Blender: x rechts, y hinten, z oben, Meter."""
import numpy as np


def length(*c):
    return np.sqrt(sum(ci * ci for ci in c))


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def round_rect2(px, py, hx, hy, r):
    r = np.minimum(r, np.minimum(hx, hy))
    qx = np.abs(px) - hx + r
    qy = np.abs(py) - hy + r
    return length(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def ellipsoid(p, c, r):
    x = (p[0] - c[0]) / r[0]
    y = (p[1] - c[1]) / r[1]
    z = (p[2] - c[2]) / r[2]
    k0 = np.sqrt(x * x + y * y + z * z)
    k1 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def box(p, c, h, r=0.0):
    qx = np.abs(p[0] - c[0]) - h[0] + r
    qy = np.abs(p[1] - c[1]) - h[1] + r
    qz = np.abs(p[2] - c[2]) - h[2] + r
    return length(np.maximum(qx, 0), np.maximum(qy, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r


def tube(p, pts, radii, yscale=1.0):
    """Verjüngter Schlauch entlang einer Polylinie; yscale < 1 plättet den Querschnitt (Tiefe)."""
    pts = [np.asarray(q, float) for q in pts]
    best = None
    tpar = None
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        L2 = float(ab @ ab)
        t = ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1] + (p[2] - a[2]) * ab[2]) / L2
        t = np.clip(t, 0.0, 1.0)
        dx = p[0] - (a[0] + t * ab[0])
        dy = (p[1] - (a[1] + t * ab[1])) / yscale
        dz = p[2] - (a[2] + t * ab[2])
        r = radii[i] + (radii[i + 1] - radii[i]) * t
        d = np.sqrt(dx * dx + dy * dy + dz * dz) - r
        s = i + t
        if best is None:
            best, tpar = d, s
        else:
            m = d < best
            best = np.where(m, d, best)
            tpar = np.where(m, s, tpar)
    return best, tpar


def plane(p, origin, normal):
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    return (p[0] - origin[0]) * n[0] + (p[1] - origin[1]) * n[1] + (p[2] - origin[2]) * n[2]


def torus_ellipse(p, c, rx, ry_, tilt, rad, n=96):
    """Wulst entlang einer (gekippten) Ellipse in der x-y-Ebene um c; tilt hebt die Rückseite (z += tilt*y)."""
    best = None
    for i in range(n):
        a = 2 * np.pi * i / n
        qx = c[0] + rx * np.cos(a)
        qy = c[1] + ry_ * np.sin(a)
        qz = c[2] + tilt * (qy - c[1])
        d = length(p[0] - qx, p[1] - qy, p[2] - qz)
        best = d if best is None else np.minimum(best, d)
    return best - rad
