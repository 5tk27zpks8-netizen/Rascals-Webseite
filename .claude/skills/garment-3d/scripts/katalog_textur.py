"""Katalogtextur 1:1: Teil aus dem Katalogbild freistellen, auf den Modellumriss dehnen, entschatten.

Aufruf (aus teamshop-3d/; braucht numpy, scipy, Pillow, opencv-python-headless):
  python3 ../.claude/skills/garment-3d/scripts/katalog_textur.py KAT_IMG_DIR [ID ...]

KAT_IMG_DIR: Ausgabe von katalog-pipeline/scripts/extract.py (Ordner mit sNN_K.jpg/png).
Liest .modelle-roh/<base>.json (Feld "projektion") und die Umrissmasken des Modells.
Schreibt public/texturen/<id>-vorne.webp, -hinten.webp und src/data/texturen.json.

Vorgehen je Ansicht:
1. Hintergrund aus dem Bildrand schätzen, Teil per Farbabstand freistellen (größte Flächen).
2. Zuordnung: Lage senkrecht stückweise linear (oben, Schulterlinie, Ärmelende, Saum); Maßstab einheitlich,
   so dass das breiteste Motiv je Seite die Katalogbreite aus products.json hat.
3. Großflächige Licht- und Schattenverläufe aus dem Foto herausrechnen (das 3D-Licht macht sie neu),
   Drucke, Stoffstruktur und Farbe bleiben 1:1.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SKALA = 0.0015  # Meter je Texturpixel


def lade_bild(kat, slide):
    for k in range(4):
        for ext in ("jpg", "png", "jpeg"):
            f = os.path.join(kat, f"s{slide:02d}_{k}.{ext}")
            if os.path.exists(f):
                return np.asarray(Image.open(f).convert("RGB")).astype(np.float32) / 255.0
    return None


def freistellen(img):
    """Maske der Kleidungsstücke per GrabCut (OpenCV): Rand ist sicher Hintergrund, deutlich vom Rand
    abweichende Farben sind wahrscheinlich Stoff. Kommt mit Vignette und Bodenschatten zurecht."""
    import cv2

    H, W, _ = img.shape
    u8 = (img * 255).astype(np.uint8)[..., ::-1].copy()
    b = max(3, int(0.02 * min(H, W)))
    rand = np.concatenate([img[:b].reshape(-1, 3), img[-b:].reshape(-1, 3), img[:, :b].reshape(-1, 3), img[:, -b:].reshape(-1, 3)])
    bg = np.median(rand, 0)
    d = np.linalg.norm(img - bg, axis=2)
    gc = np.full((H, W), cv2.GC_PR_BGD, np.uint8)
    gc[d > 0.18] = cv2.GC_PR_FGD
    gc[:b] = gc[-b:] = cv2.GC_BGD
    gc[:, :b] = gc[:, -b:] = cv2.GC_BGD
    bgm = np.zeros((1, 65), np.float64)
    fgm = np.zeros((1, 65), np.float64)
    cv2.grabCut(u8, gc, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
    m = (gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)
    m = ndi.binary_opening(m, iterations=2)
    m = ndi.binary_closing(m, iterations=3)
    # nur kleine Löcher schließen; die Lücke zwischen Arm und Rumpf ist Hintergrund
    loch = ndi.binary_fill_holes(m) & ~m
    ll, nl = ndi.label(loch)
    if nl:
        gr = ndi.sum(loch, ll, range(1, nl + 1))
        ys, xs = np.nonzero(m)
        bgc = np.median(img[~m], 0)
        for k in range(nl):
            hk = ll == k + 1
            if gr[k] < 0.002 * m.sum():
                m |= hk
                continue
            # Lücke Arm/Rumpf: hintergrundfarben und seitlich; helle Drucke mitten im Teil bleiben Stoff
            hy, hx = np.nonzero(hk)
            lab_k, _ = ndi.label(m)
            comp = lab_k == np.bincount(lab_k[ndi.binary_dilation(hk) & m]).argmax()
            cx = np.nonzero(comp)[1]
            rel = (hx.mean() - cx.min()) / max(cx.max() - cx.min(), 1)
            farbe = np.linalg.norm(np.median(img[hk], 0) - bgc)
            if not (farbe < 0.12 and (rel < 0.3 or rel > 0.7)):
                m |= hk
    lab, n = ndi.label(m)
    if n == 0:
        return []
    areas = ndi.sum(m, lab, range(1, n + 1))
    big = [i + 1 for i in np.argsort(areas)[::-1] if areas[i] > 0.25 * areas.max()][:2]
    comps = []
    for li in big:
        cm = lab == li
        ys, xs = np.nonzero(cm)
        comps.append((xs.mean(), cm))
    if len(comps) == 1:
        # Vorder- und Rückansicht berühren sich: an der schmalsten Stelle in der Mitte trennen
        cm = comps[0][1]
        ys, xs = np.nonzero(cm)
        x0, x1 = xs.min(), xs.max()
        breite = cm.sum(0).astype(float)
        mitte = np.arange(int(x0 + 0.35 * (x1 - x0)), int(x0 + 0.65 * (x1 - x0)))
        if len(mitte) and (x1 - x0) > 1.4 * (ys.max() - ys.min()):
            xc = int(mitte[np.argmin(breite[mitte])])
            a = cm.copy()
            a[:, xc:] = False
            c2 = cm.copy()
            c2[:, :xc] = False
            comps = [(0, a), (1, c2)]
    comps.sort(key=lambda t: t[0])
    return [c for _, c in comps]


def kanten(mask):
    """Je Zeile linke und rechte Außenkante (NaN, wo leer)."""
    H = mask.shape[0]
    L = np.full(H, np.nan)
    R = np.full(H, np.nan)
    for r in range(H):
        c = np.nonzero(mask[r])[0]
        if len(c):
            L[r], R[r] = c[0], c[-1]
    return L, R


def glatt(a, n=7, sigma=5.0):
    """Kante je Zeile beruhigen (Median gegen Ausreißer, dann weich), sonst zackt die Zuordnung."""
    ok = ~np.isnan(a)
    out = a.copy()
    if ok.sum() > n:
        v = ndi.median_filter(a[ok], size=n, mode="nearest")
        out[ok] = ndi.gaussian_filter1d(v, sigma, mode="nearest")
    return out


def entschatten(img, mask, staerke=0.75):
    """Großflächiges Studiolicht herausrechnen. Helle Drucke zählen nicht zum Lichtverlauf
    (Luminanz vorher auf den Stoffbereich begrenzt), sonst würden Schriftzüge abgedunkelt."""
    lum = img @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lo, hi = np.percentile(lum[mask], [5, 70])
    lc = np.clip(lum, lo, hi)
    w = mask.astype(np.float32)
    sig = max(img.shape[:2]) / 14
    low = ndi.gaussian_filter(lc * w, sig) / (ndi.gaussian_filter(w, sig) + 1e-6)
    ref = float(np.median(lc[mask]))
    f = (ref / np.maximum(low, 1e-3)) ** staerke
    return np.clip(img * f[..., None], 0, 1)


def aermel_ende(mask):
    """Zeile (relativ 0..1 von oben), an der die Ärmel enden: stärkster Breitensprung im mittleren Bereich."""
    L, R = kanten(mask)
    rows = np.nonzero(~np.isnan(L))[0]
    r0, r1 = rows[0], rows[-1]
    span = np.nan_to_num(R - L)[r0:r1 + 1]
    span = ndi.gaussian_filter1d(span, max(1.0, 0.006 * len(span)))
    d = np.gradient(span)
    a, b = int(0.3 * len(span)), int(0.92 * len(span))
    k = a + int(np.argmin(d[a:b]))
    drop = span[max(k - int(0.03 * len(span)), 0)] - span[min(k + int(0.03 * len(span)), len(span) - 1)]
    return (k / len(span)) if drop > 0.08 * span.max() else None


def schulter(mask):
    """Zeile (relativ 0..1 von oben), ab der die Breite über 60 % der größten Breite steigt (Schulterlinie)."""
    L, R = kanten(mask)
    rows = np.nonzero(~np.isnan(L))[0]
    r0, r1 = rows[0], rows[-1]
    span = np.nan_to_num(R - L)[r0:r1 + 1]
    span = ndi.gaussian_filter1d(span, max(1.0, 0.006 * len(span)))
    k = int(np.argmax(span > 0.6 * span.max()))
    return k / len(span)


def projizieren(foto, fmask, mmask, breite_m=None):
    """Foto (freigestellt) auf den Modellumriss abbilden. Ergebnis im Rahmen der Modellmaske.
    Senkrecht: stückweise linear über oben, Schulterlinie, Ärmelende, Saum (Lage der Motive).
    Maßstab: einheitlich in beiden Achsen, so dass die Motive die im Katalog gemessene Breite haben
    (breite_m = breitestes Motiv dieser Seite); ohne Angabe über die Rumpfbreite am Saum."""
    Hm, Wm = mmask.shape
    rows_m = np.nonzero(mmask.any(1))[0]
    rows_i = np.nonzero(fmask.any(1))[0]
    rm0, rm1 = rows_m[0], rows_m[-1]
    ri0, ri1 = rows_i[0], rows_i[-1]
    Lm, Rm = kanten(mmask)
    Lm, Rm = glatt(Lm), glatt(Rm)
    # Fotokante leicht nach innen: dort mischt sich sonst Hintergrundgrau in den Stoff
    fkern = ndi.binary_erosion(fmask, iterations=2)
    Li, Ri = kanten(fkern)
    Li, Ri = glatt(Li), glatt(Ri)
    am, ai = aermel_ende(mmask), aermel_ende(fkern)
    # Schulterlinie als zweiter Anker: Brustmotive sitzen dann im selben Abstand zum Ausschnitt wie im Katalog
    sm, si = schulter(mmask), schulter(fkern)
    tm = [0.0, sm, 1.0]
    ti = [0.0, si, 1.0]
    if am is not None and ai is not None and abs(am - ai) < 0.2 and am > sm + 0.05 and ai > si + 0.05:
        tm, ti = [0.0, sm, am, 1.0], [0.0, si, ai, 1.0]
    rr = np.arange(Hm)
    ri = ri0 + np.interp((rr - rm0) / max(rm1 - rm0, 1), tm, ti) * (ri1 - ri0)

    def rumpf(L, R, r0, r1):
        rs = np.arange(int(r1 - 0.08 * (r1 - r0)), r1 - 1)
        return float(np.nanmedian(R[rs] - L[rs])), float(np.nanmedian((R[rs] + L[rs]) / 2))

    wm, cm = rumpf(Lm, Rm, rm0, rm1)
    wi, ci0 = rumpf(Li, Ri, ri0, ri1)
    # Motive im Foto: Mitte und Breite
    g = np.median(foto[fkern], 0)
    # nur im Inneren suchen: Lichtkanten am Umriss und Bündchen sind keine Motive
    innen = ndi.binary_erosion(fkern, iterations=max(3, int(0.03 * fkern.shape[1])))
    mi_weich = motivmaske(foto, innen, g, ri0 + si * (ri1 - ri0))
    mi = mi_weich > 0.5
    # kleine Reste (Bündchenkanten, Lichtpunkte) zählen nicht zur Motivbreite
    lab, n = ndi.label(mi)
    if n:
        # Bündchen und Ärmelkanten liegen am Umriss; Brust- und Rückenmotive halten Abstand zur Kante
        # (nur seitliche und untere Kanten zählen; Ausschnitt und Kragen oben sind kein Ausschlussgrund)
        voll = fkern.copy()
        voll[: int(ri0 + si * (ri1 - ri0)) + 1] = True
        rand_d = ndi.distance_transform_edt(voll)
        abstand = ndi.minimum(rand_d, lab, range(1, n + 1))
        fl = ndi.sum(mi, lab, range(1, n + 1)) * (np.asarray(abstand) > 0.055 * fkern.shape[1])
        mi = np.isin(lab, 1 + np.nonzero(fl >= 0.05 * max(fl.max(), 1))[0]) if fl.max() > 0 else np.zeros_like(mi)
        mi_weich = mi_weich * ndi.binary_dilation(mi, iterations=2)
    if mi.any():
        ys, xs = np.nonzero(mi)
        cyi, cxi = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        bpx = xs.max() - xs.min() + 1
    else:
        cyi, cxi, bpx = (ri0 + ri1) / 2, ci0, None
    rc = float(np.interp(cyi, ri, rr))
    # Maßstab aus der Katalogbreite, aber nie größer als im Foto relativ zur Teilbreite auf Motivhöhe
    # (der Schnitt ist nicht überall gleich weit wie das Katalogteil; der Druck soll den gleichen Anteil
    # der Rücken- bzw. Brustbreite einnehmen wie im Katalog)
    k_rumpf = wi / max(wm, 1.0)
    rci = int(np.clip(round(rc), rm0, rm1))
    cyr = int(np.clip(round(cyi), ri0, ri1))
    bm, bi = float(Rm[rci] - Lm[rci]), float(Ri[cyr] - Li[cyr])
    k_lokal = bi / bm if (bm > 0 and bi > 0 and np.isfinite(bm) and np.isfinite(bi)) else k_rumpf
    k_breite = bpx / (breite_m / SKALA) if (breite_m and bpx) else k_rumpf
    k = max(k_breite, k_lokal)
    if os.environ.get("KT_DEBUG"):
        print("    k_breite", round(k_breite, 3), "k_lokal", round(k_lokal, 3), "k_rumpf", round(k_rumpf, 3))
    cxm = cm + (cxi - ci0) / k
    # jeder Abtastpunkt außerhalb des Stoffs im Foto springt auf den nächsten Stoffpixel (nie Hintergrund)
    near = ndi.distance_transform_edt(~fkern, return_distances=False, return_indices=True)
    Hf, Wf = fkern.shape
    out = np.zeros((Hm, Wm, 3), np.float32)
    alpha = np.zeros((Hm, Wm), np.float32)
    ok = np.zeros((Hm, Wm), bool)
    cc = np.arange(Wm)
    for r in range(rm0, rm1 + 1):
        sel = mmask[r]
        if not sel.any():
            continue
        ys = np.full(sel.sum(), cyi + (r - rc) * k)
        xs = (cxi + (cc - cxm) * k)[sel]
        yi = np.clip(np.round(ys).astype(int), 0, Hf - 1)
        xi = np.clip(np.round(xs).astype(int), 0, Wf - 1)
        aus = ~fkern[yi, xi] | (ys < 0) | (ys > Hf - 1) | (xs < 0) | (xs > Wf - 1)
        # Alpha direkt aus der Motivmaske des Fotos (außerhalb des Fotostoffs nie Motiv)
        a = ndi.map_coordinates(mi_weich, [ys, xs], order=1, mode="constant", cval=0.0)
        a[aus] = 0.0
        alpha[r, sel] = a
        ys[aus] = near[0][yi[aus], xi[aus]]
        xs[aus] = near[1][yi[aus], xi[aus]]
        for c in range(3):
            out[r, sel, c] = ndi.map_coordinates(foto[..., c], [ys, xs], order=3, mode="nearest")
        ok[r, sel] = True
    out = np.clip(out, 0, 1)
    # Randausgleich: im Foto sind die Umrisskanten abgeschattet; an den Modellseiten wird genau diese
    # Kante gestreckt. Die äußersten 3,5 cm je Zeile übernehmen die Farbe von weiter innen.
    D = 0.035 / SKALA
    dh = ndi.distance_transform_edt(ok, sampling=(1000.0, 1.0))
    kern = ok & (dh >= D)
    if kern.any():
        ki = ndi.distance_transform_edt(~kern, sampling=(1000.0, 1.0), return_distances=False, return_indices=True)
        band = ok & ~kern
        out[band] = out[ki[0][band], ki[1][band]]
    dist, idx = ndi.distance_transform_edt(~ok, return_distances=True, return_indices=True)
    out = out[idx[0], idx[1]]
    # weit außerhalb des Umrisses: ruhige Stofffarbe statt gestreckter Randpixel (Mip-Maps bluten sonst)
    gg = np.median(out[ok], 0) if ok.any() else np.zeros(3)
    w = np.clip((dist - 6) / 10, 0, 1)[..., None]
    return out * (1 - w) + gg * w, np.clip(alpha, 0, 1)


SCHWELLE = 0.17  # Farbabstand, ab dem ein Pixel als Motiv statt Stoff gilt


def abstand(tex, g):
    """Farbabstand zur Stofffarbe g: helle Abweichung zählt voll, dunkle (Falten, Schatten) nur schwach,
    Buntheit verstärkt."""
    lum_w = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lum = tex @ lum_w
    lg = float(g @ lum_w)
    chroma = (tex - lum[..., None]) - (g - lg)
    dl = lum - lg
    return np.sqrt(np.where(dl > 0, dl, 0.35 * dl) ** 2 + (1.6 * np.linalg.norm(chroma, axis=-1)) ** 2)


def stofffarbe_im_motiv(root, motiv, g):
    """Anteil der Motivfläche, der sich farblich nicht vom Stoff abhebt (z. B. Navy-Konturen auf Navy-Stoff).
    Solche Motive lassen sich aus dem Foto nicht freistellen; sie kommen als saubere Katalog-Motivdatei."""
    f = os.path.join(root, "public/motive", f"{motiv}.webp")
    if not os.path.exists(f):
        return 0.0
    a = np.asarray(Image.open(f).convert("RGBA"), dtype=np.float32) / 255.0
    deckend = a[..., 3] > 0.8
    if not deckend.any():
        return 0.0
    return float((abstand(a[..., :3][deckend], g) < SCHWELLE).mean())


def motivmaske(tex, inside, g, z_schulter=None):
    """Drucke, Schriftzüge und Logos im projizierten Foto finden (Alpha 0..1).
    Stoff = Grundfarbe mit Hell/Dunkel aus Falten und Wäsche; Motiv = deutlich heller oder andersfarbig.
    Dünne lange Teile (Kordeln, Nähte) und Kleinstteile (Etiketten) zählen nicht."""
    d = abstand(tex, g)
    m = (d > SCHWELLE) & inside
    m = ndi.binary_opening(m, iterations=1)
    m = ndi.binary_closing(m, iterations=1)
    # nur winzige Löcher schließen (Sprenkel im Druck); Buchstabeninnenräume in Stofffarbe bleiben Stoff
    loch = ndi.binary_fill_holes(m) & ~m
    ll, nl = ndi.label(loch)
    if nl:
        gr = ndi.sum(loch, ll, range(1, nl + 1))
        # eingeschlossene Flächen in anderer Farbe als der Stoff gehören zum Motiv (z. B. Navy im Helm auf Schwarz)
        dm = ndi.median(d, ll, range(1, nl + 1))
        m |= np.isin(ll, 1 + np.nonzero((gr < 0.3e-4 / SKALA ** 2) | (np.asarray(dm) > 0.08))[0])
    m &= inside
    lab, n = ndi.label(m)
    keep = np.zeros(n + 1, bool)
    cm = 0.01 / SKALA
    for k, sl in enumerate(ndi.find_objects(lab), 1):
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        area = int((lab[sl] == k).sum())
        duenn = min(h, w) < 2.5 * cm and max(h, w) > 3 * min(h, w)
        # über der Schulterlinie liegen Etiketten, Kapuzeninnenseite und Ösen, keine Motive
        oben = z_schulter is not None and (sl[0].start + sl[0].stop) / 2 < z_schulter
        keep[k] = area >= 4 * cm * cm and not duenn and not oben
    m = keep[lab]
    a = ndi.gaussian_filter(m.astype(np.float32), 0.8)
    return np.clip(a * 1.4 - 0.2, 0, 1)


def schaerfen(img, staerke=0.6, r=1.2):
    return np.clip(img + staerke * (img - ndi.gaussian_filter(img, (r, r, 0))), 0, 1)


def main():
    kat = sys.argv[1]
    only = set(sys.argv[2:])
    root = os.getcwd()
    products = json.load(open(os.path.join(root, "src/data/products.json")))
    outdir = os.path.join(root, "public/texturen")
    os.makedirs(outdir, exist_ok=True)
    reg_f = os.path.join(root, "src/data/texturen.json")
    reg = json.load(open(reg_f)) if os.path.exists(reg_f) else {}
    for p in products:
        if only and p["id"] not in only:
            continue
        info_f = os.path.join(root, ".modelle-roh", f"{p['base']}.json")
        if not os.path.exists(info_f):
            continue
        info = json.load(open(info_f))
        proj = info.get("projektion")
        zonen = info.get("zones", {})
        if not proj:
            continue
        img = lade_bild(kat, p["slide"])
        if img is None:
            print(p["id"], ": kein Katalogbild")
            continue
        comps = freistellen(img)
        if not comps:
            print(p["id"], ": nichts freigestellt")
            continue
        views = ["vorne", "hinten"] if len(comps) == 2 and "back" in p["viewsFromCatalog"] else ["vorne"]
        eintrag = {}
        grund = []
        f = SKALA / proj["px"]
        masken = {}
        for seite in ("vorne", "hinten"):
            mm = np.asarray(Image.open(os.path.join(root, ".modelle-roh", proj[seite]))) > 127
            Hm, Wm = mm.shape
            masken[seite] = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((int(Wm / f), int(Hm / f)), Image.NEAREST)) > 127
        # Rahmen eng um den Modellumriss (beide Seiten, Spalten der Rückseite gespiegelt), 2 cm Rand
        alle = masken["vorne"] | masken["hinten"][:, ::-1]
        ys, xs = np.nonzero(alle)
        rand = int(0.02 / SKALA)
        H0, W0 = alle.shape
        c0, c1 = max(xs.min() - rand, 0), min(xs.max() + rand + 1, W0)
        r0, r1 = max(ys.min() - rand, 0), min(ys.max() + rand + 1, H0)
        rahmen = {
            "x0": proj["x0"] + c0 * SKALA, "x1": proj["x0"] + c1 * SKALA,
            "z0": proj["z0"] - r0 * SKALA, "z1": proj["z0"] - r1 * SKALA,
        }
        decals = []
        for seite, fm in zip(views, comps):
            mm = masken[seite]
            # Rückseite: Spalte wächst mit -x, Rahmen also gespiegelt ausschneiden
            mm = mm[r0:r1, c0:c1] if seite == "vorne" else mm[:, ::-1][r0:r1, c0:c1][:, ::-1]
            ys, xs = np.nonzero(fm)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            foto = entschatten(img[y0:y1, x0:x1], fm[y0:y1, x0:x1])
            drucke = [q for q in p["prints"] if zonen.get(q["zone"], {}).get("side") == ("front" if seite == "vorne" else "back")]
            breiten = [q["widthCm"] / 100 for q in drucke]
            g = np.median(foto[fm[y0:y1, x0:x1]], 0)
            grund.append(g)
            # Motive mit Flächen in Stofffarbe: ganze Seite als Decal aus der Katalog-Motivdatei
            if drucke and all(stofffarbe_im_motiv(root, q["motif"], g) > 0.1 for q in drucke):
                decals += [q["motif"] for q in drucke]
                print(f"  {seite}: Motive in Stofffarbe -> Decal {', '.join(q['motif'] for q in drucke)}")
                continue
            tex, alpha = projizieren(foto, fm[y0:y1, x0:x1], mm, max(breiten) if breiten else None)
            # nur die Motive übernehmen (Alpha); der Stoff selbst kommt aus dem Material in der Katalogfarbe
            rgba = np.dstack([schaerfen(tex), alpha])
            fn = f"{p['id']}-{seite}.webp"
            Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(outdir, fn), quality=90, method=6)
            print(f"  {seite}: Motivfläche {alpha.sum() * SKALA * SKALA * 1e4:.0f} cm²")
            eintrag[seite] = f"texturen/{fn}"
        g = np.mean(grund, 0)
        eintrag["grund"] = "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in g)
        eintrag["rahmen"] = {k: round(v, 4) for k, v in rahmen.items()}
        if decals:
            eintrag["decals"] = decals
        if "vorne" not in eintrag:
            print(p["id"], ": Vorderseite nicht aus dem Foto")
            continue
        reg[p["id"]] = eintrag
        print(p["id"], "->", ", ".join(k for k in eintrag if k in ("vorne", "hinten")), eintrag["grund"])
    with open(reg_f, "w") as fh:
        json.dump(dict(sorted(reg.items())), fh, indent=1, ensure_ascii=False)
        fh.write("\n")


if __name__ == "__main__":
    main()
