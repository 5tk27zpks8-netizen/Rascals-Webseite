"""Baut einen Grundschnitt headless mit Blender (bpy) und exportiert GLB + Zonen-JSON.

Aufruf:  /opt/tools/bpyenv/bin/python build_base.py BASE OUTDIR [--lod detail|rack|both] [--preview PNG --color #hex]
Ablauf:  SDF-Schnittform -> Marching Cubes -> Öffnungen entfernen -> glätten -> dezimieren
         -> Stoff-Fall (Cloth-Sim, am Bügel fixiert) -> AO/Rippe/Naht als Vertexfarbe -> UV (Box, 10 cm je Einheit)
         -> Stoffdicke (Solidify, Innenseite eigenes Material) -> Details -> GLB.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402  (zuerst: macht bmesh/mathutils verfügbar)
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from scipy.ndimage import map_coordinates  # noqa: E402
from skimage.measure import marching_cubes  # noqa: E402

import bases  # noqa: E402

TARGET_TRIS = {"detail": 56000, "rack": 9000}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color=(0.8, 0.8, 0.8), rough=0.85, metal=0.0, sheen=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if sheen > 0:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = 0.5
    return m


def hex2rgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def evaluate_volume(b):
    (x0, x1), (y0, y1), (z0, z1) = b.bounds
    h = b.voxel
    xs = np.arange(x0, x1 + h, h)
    ys = np.arange(y0, y1 + h, h)
    zs = np.arange(z0, z1 + h, h)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    P = (X.ravel(), Y.ravel(), Z.ravel())
    d = b.solid(P)
    for o in b.openings(P).values():
        d = np.maximum(d, -o)
    vol = d.reshape(X.shape).astype(np.float32)
    return vol, (x0, y0, z0), h


def sample(vol, origin, h, pts):
    idx = [(pts[:, i] - origin[i]) / h for i in range(3)]
    return map_coordinates(vol, idx, order=1, mode="nearest")


def mesh_from_volume(b, vol, origin, h):
    verts, faces, _, _ = marching_cubes(vol, 0.0, spacing=(h, h, h))
    verts = verts + np.array(origin)
    P = (verts[:, 0], verts[:, 1], verts[:, 2])
    raw = b.solid(P)
    inside = raw < -0.3 * h  # liegt auf einer Öffnungsfläche
    bm = bmesh.new()
    bv = [bm.verts.new(v) for v in verts]
    bm.verts.ensure_lookup_table()
    for f in faces:
        if inside[f[0]] and inside[f[1]] and inside[f[2]]:
            continue
        try:
            bm.faces.new((bv[f[0]], bv[f[1]], bv[f[2]]))
        except ValueError:
            pass
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    # kleine Splitter entfernen
    bm.faces.ensure_lookup_table()
    seen = set()
    comps = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack = [f]
        comp = []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            comp.append(g)
            for e in g.edges:
                for n in e.link_faces:
                    if n.index not in seen:
                        seen.add(n.index)
                        stack.append(n)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    small = [f for c in comps[1:] if len(c) < 400 for f in c]
    bmesh.ops.delete(bm, geom=small, context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=h * 0.05)
    bmesh.ops.dissolve_degenerate(bm, dist=h * 0.15, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Öffnungskanten (Saum, Ärmel, Hals): Treppen der Voxel entlang der Randschleife glätten
    bverts = [v for v in bm.verts if v.is_boundary]
    for _ in range(16):
        new = {}
        for v in bverts:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                new[v] = v.co * 0.5 + (nb[0].co + nb[1].co) * 0.25
        for v, c in new.items():
            v.co = c
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(b.kind)
    bm.to_mesh(me)
    bm.free()
    # Normalen nach außen: Stichprobe gegen SDF-Gradient
    ob = bpy.data.objects.new("stoff", me)
    bpy.context.scene.collection.objects.link(ob)
    v = np.array([vv.co for vv in me.vertices])
    n = np.array([vv.normal for vv in me.vertices])
    s_out = sample(vol, origin, h, v + n * h)
    if np.mean(s_out > 0) < 0.5:
        me.flip_normals()
    return ob


def apply_modifier(ob, mod):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    ob.modifiers.remove(mod)
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)


def decimate(ob, target_tris, b=None):
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris <= target_tris:
        return
    m = ob.modifiers.new("dec", "DECIMATE")
    m.ratio = target_tris / tris
    m.use_collapse_triangulate = True
    if b is not None:
        # Nähte, Steppnähte und Rippen schützen: dort bleiben kleine Dreiecke, flache Stoffflächen werden grob
        v = np.array([vv.co for vv in ob.data.vertices])
        mk = b.masks((v[:, 0], v[:, 1], v[:, 2]))
        # Blender reduziert nach Gruppengewicht; invertiert: Gewicht 1 = frei, Nahtbereiche (kleines Gewicht) bleiben fein
        w = np.clip(np.maximum.reduce([np.asarray(x, dtype=float) for x in mk]), 0, 1)
        vg = ob.vertex_groups.new(name="schutz")
        for i in range(len(w)):
            vg.add([i], float(0.85 * w[i]), "REPLACE")
        m.vertex_group = "schutz"
        m.invert_vertex_group = True
        m.vertex_group_factor = 1.0
    apply_modifier(ob, m)


def drape(ob, b):
    """Kurzer Stoff-Fall: oben am Bügel fixiert, Schwerkraft, leichte Schrumpfung erzeugt Zugfalten."""
    if b.kind != "top":
        return
    frames = b.p.get("drape_frames", 12)
    me = ob.data
    v = np.array([vv.co for vv in me.vertices])
    S = b.S(v[:, 0])
    pin = (v[:, 2] > S - 0.035) | (v[:, 2] > -0.02)
    vg = ob.vertex_groups.new(name="pin")
    vg.add([int(i) for i in np.nonzero(pin)[0]], 1.0, "REPLACE")
    cl = ob.modifiers.new("cloth", "CLOTH")
    st = cl.settings
    st.quality = 6
    st.mass = 0.25
    st.tension_stiffness = 80
    st.compression_stiffness = 80
    st.shear_stiffness = 10
    st.bending_stiffness = 0.6
    st.shrink_min = 0.012
    st.vertex_group_mass = "pin"
    cl.collision_settings.use_self_collision = False
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = frames
    cl.point_cache.frame_start = 1
    cl.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    apply_modifier(ob, cl)
    sc.frame_set(1)
    # Spitzen (einzelne instabile Punkte) erkennen: Versatz weicht stark vom Nachbarmittel ab
    me = ob.data
    after = np.array([vv.co for vv in me.vertices])
    delta = after - v
    nb = [[] for _ in range(len(v))]
    for e in me.edges:
        a, c = e.vertices
        nb[a].append(c)
        nb[c].append(a)
    fixed = 0
    for _ in range(8):
        mean_nb = np.array([delta[n].mean(0) if n else delta[i] for i, n in enumerate(nb)])
        dev = np.linalg.norm(delta - mean_nb, axis=1)
        bad = dev > 0.006
        if not bad.any():
            break
        fixed += int(bad.sum())
        delta[bad] = mean_nb[bad]
    me.vertices.foreach_set("co", (v + delta).ravel())
    me.update()
    mag = np.linalg.norm(delta, axis=1)
    print("Stoff-Fall: Punkte", len(v), "Spitzen geglättet:", fixed, "Versatz p50/p95/max", *np.round(np.percentile(mag, [50, 95, 100]), 4))


def drape_koerper(ob, b, g):
    """Ghost-Mannequin: Stoff auf die unsichtbare Körperform (1,90 m, 90 kg) legen.
    1. Punkte im Körper nach außen schieben (geglättet), 2. Stofffall mit Kollision, 3. Körper löschen."""
    import koerper

    body = koerper.koerper_objekt("koerper_kollision", voxel=0.008, abd=b.p.get("arm_abd", 0.0))
    bvh = raycaster(body)
    me = ob.data
    v0 = np.array([vv.co for vv in me.vertices])
    nb = [[] for _ in range(len(v0))]
    for e in me.edges:
        a, c = e.vertices
        nb[a].append(c)
        nb[c].append(a)
    v = v0.copy()
    # erst absenken, bis die Schultern auf dem Körper aufliegen (sonst fällt der Stoff vom festen Kragen weg)
    gaps = []
    for P in v:
        if abs(P[0]) < 0.06 or abs(P[0]) > 0.19 or P[2] < float(b.S(np.array(P[0]))) - 0.012:
            continue
        hit = bvh.ray_cast(Vector((P[0], P[1], P[2] + 0.001)), Vector((0, 0, -1)))
        if hit[0] is not None:
            gaps.append(P[2] - hit[0].z)
    if gaps:
        dz = float(np.percentile(gaps, 15)) - 0.008
        v[:, 2] -= dz
        b.p["_abgesenkt"] = dz
        print("Körper: abgesenkt um", round(dz, 4), "aus", len(gaps), "Schulterpunkten")
    # Schulterlinie des Körpers für den Bügel merken
    sch = []
    for x in np.concatenate([np.linspace(-0.22, -0.09, 8), np.linspace(0.09, 0.22, 8)]):
        hit = bvh.ray_cast(Vector((float(x), 0.0, 0.5)), Vector((0, 0, -1)))
        sch.append((float(x), float(hit[0].z) if hit[0] is not None else None))
    b.p["_schulter"] = sch
    for it in range(30):
        push = np.zeros_like(v)
        for i, P in enumerate(v):
            hit = bvh.find_nearest(Vector(P))
            if hit[0] is None:
                continue
            q, n = np.array(hit[0]), np.array(hit[1])
            d = float(np.dot(P - q, n))
            if d < 0.007:
                push[i] = n * (0.007 - d)
        if not np.any(push):
            break
        # Verschiebung weich verteilen, damit keine Knicke entstehen
        for _ in range(3):
            push = 0.5 * push + 0.5 * np.array([push[n_].mean(0) if n_ else push[i] for i, n_ in enumerate(nb)])
        v = v + push * 1.3
    # Stoff bekommt in der Simulation mehr Weite (Schrumpfung < 0): die Länge vorher ausgleichen,
    # damit der Saum bleibt, wo er ist; die zusätzliche Weite legt sich in Hängefalten
    weite = float(os.environ.get("SIM_WEITE", b.p.get("weite", 0.05)))
    ztop = float(v[:, 2].max())
    v[:, 2] = ztop + (v[:, 2] - ztop) / (1 + weite)
    me.vertices.foreach_set("co", v.ravel())
    me.update()
    # feste Punkte: Kragen/Kapuze und die Schulternaht
    pin = np.zeros(len(v), dtype=bool)
    k0, k1 = g["info"].get("kragen_v", (0, 0))
    pin[k0:k1] = True
    for i in g["info"].get("neck_loop", []):
        pin[i] = True
    vg = ob.vertex_groups.new(name="pin")
    vg.add([int(i) for i in np.nonzero(pin)[0]], 1.0, "REPLACE")
    col = body.modifiers.new("koll", "COLLISION")
    body.collision.thickness_outer = 0.004
    body.collision.cloth_friction = 8
    cl = ob.modifiers.new("cloth", "CLOTH")
    st = cl.settings
    st.quality = 7
    # Masse je Punkt: ganzes Teil rund 250 g (Blender rechnet die Masse pro Punkt)
    st.mass = b.p.get("gewicht", 0.25) / len(v)
    steif = b.p.get("steif", 1.0)
    st.tension_stiffness = 40 * steif
    st.compression_stiffness = 40 * steif
    st.shear_stiffness = 10 * steif
    st.bending_stiffness = float(os.environ.get("SIM_BIEGE", b.p.get("biege", 0.5))) * steif
    st.shrink_min = -weite
    st.air_damping = 2.0
    st.vertex_group_mass = "pin"
    cs = cl.collision_settings
    cs.distance_min = 0.004
    cs.use_self_collision = False
    frames = int(os.environ.get("SIM_FRAMES", b.p.get("sim_frames", 48)))
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = frames
    cl.point_cache.frame_start = 1
    cl.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    apply_modifier(ob, cl)
    sc.frame_set(1)
    after = np.array([vv.co for vv in ob.data.vertices])
    # Hängend flacher als am Körper: Tiefe ab Brusthöhe stauchen (Kragen bleibt rund), damit das Seitenprofil
    # nicht wie eine Tonne wirkt
    tf = float(b.p.get("tiefe_faktor", 1.0))
    if tf != 1.0:
        zt = float(after[:, 2].max())
        w = np.clip((zt - after[:, 2] - 0.06) / 0.12, 0.0, 1.0)
        yc = float(np.median(after[:, 1]))
        after[:, 1] = yc + (after[:, 1] - yc) * (1.0 - (1.0 - tf) * w)
        ob.data.vertices.foreach_set("co", after.ravel())
        ob.data.update()
    # Schulter abfallen lassen: die Füllung hebt die Schulterlinie fast waagerecht an, am Ärmelansatz
    # entsteht dann eine harte Ecke (wirkt wie ein Buckel). Katalog: schräge, weich gerundete Schulter.
    ss = b.p.get("schulter_senken")
    if ss:
        zt = float(after[:, 2].max())
        ax = np.abs(after[:, 0])
        sx = np.clip((ax - ss["x0"]) / (ss["x1"] - ss["x0"]), 0.0, 1.0)
        sx = sx * sx * (3 - 2 * sx)
        wz = np.clip((after[:, 2] - (zt - ss["h"])) / ss["h"], 0.0, 1.0)
        after[:, 2] -= ss["d"] * sx * wz
        ob.data.vertices.foreach_set("co", after.ravel())
        ob.data.update()
    bpy.data.objects.remove(body, do_unlink=True)
    mag = np.linalg.norm(after - v, axis=1)
    print("Körper-Fall: Punkte", len(v0), "Versatz p50/p95/max", *np.round(np.percentile(mag, [50, 95, 100]), 4))


def vertex_attributes(ob, b, vol, origin, h):
    me = ob.data
    v = np.array([vv.co for vv in me.vertices])
    n = np.array([vv.normal for vv in me.vertices])
    occ = np.zeros(len(v))
    wsum = 0
    for i in range(1, 6):
        dlt = 0.008 * i
        s = sample(vol, origin, h, v + n * dlt)
        w = 1 / 2 ** i
        occ += w * np.clip((dlt - s) / dlt, 0, 1)
        wsum += w
    # Verdeckung begrenzen: aufgesetzte Teile (Kängurutasche) dürfen nicht schwarz werden
    ao = np.clip(1 - 1.1 * occ / wsum, 0.55, 1)
    ed = np.array([e.vertices[:] for e in me.edges])
    pts = [v]
    owner = [np.arange(len(v))]
    for t in (0.18, 0.36):
        for a_, b_ in ((0, 1), (1, 0)):
            pts.append(v[ed[:, a_]] + t * (v[ed[:, b_]] - v[ed[:, a_]]))
            owner.append(ed[:, a_])
    P = np.concatenate(pts)
    own = np.concatenate(owner)
    mm = b.masks((P[:, 0], P[:, 1], P[:, 2]))
    wgt = np.ones(len(P))
    wgt[: len(v)] = 2.0
    den = np.zeros(len(v))
    np.add.at(den, own, wgt)

    def filt(arr):
        acc = np.zeros(len(v))
        np.add.at(acc, own, np.asarray(arr, dtype=float) * wgt)
        return acc / den
    rib, seam = filt(mm[0]), filt(mm[1])
    # Alpha = 1 - Nähfaden (Shader hellt dort auf)
    stitch = filt(mm[2]) if len(mm) > 2 else np.zeros_like(ao)
    col = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    data = np.stack([ao, rib, seam, 1 - stitch], 1).astype(np.float32)
    col.data.foreach_set("color", data.ravel())
    me.color_attributes.active_color = col


def naht_attrs(ob, ao, dG, dT, dH, dP, rib=None):
    """Nahtkanal wie bei den Quad-Grundschnitten: Farbe (AO, Rippe, Rille, Steppnaht) + UV 'naht' (Saum, Tasche/Reihen)."""
    me = ob.data
    sc = NAHT_SKALA
    n = len(me.vertices)
    for c in list(me.color_attributes):
        me.color_attributes.remove(c)
    rib = np.zeros(n) if rib is None else rib
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    data = np.stack([ao, rib, np.clip(dG / sc, 0, 1), np.clip(dT / sc, 0, 1)], 1).astype(np.float32)
    col.data.foreach_set("color", data.ravel())
    me.color_attributes.active_color = col
    if "UVMap" not in me.uv_layers:
        box_uv(ob)
    uv2 = me.uv_layers.new(name="naht")
    lv = np.zeros(len(me.loops), dtype=int)
    me.loops.foreach_get("vertex_index", lv)
    uv2.data.foreach_set("uv", np.stack([np.clip(dH / sc, 0, 1)[lv], np.clip(dP / sc, 0, 1)[lv]], 1).astype(np.float32).ravel())
    me.uv_layers.active = me.uv_layers["UVMap"]


def edge_distance(ob, seeds, limit=0.08):
    """Kürzester Weg über die Netzkanten zu den Startpunkten (für Steppnähte entlang von Kanten)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    me = ob.data
    v = np.array([vv.co for vv in me.vertices])
    e = np.array([ed.vertices[:] for ed in me.edges])
    w = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    n = len(v)
    G = coo_matrix((np.concatenate([w, w]), (np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]))), shape=(n, n)).tocsr()
    if len(seeds) == 0:
        return np.ones(n)
    d = dijkstra(G, indices=list(seeds), min_only=True, limit=limit)
    return np.where(np.isfinite(d), d, 1.0)


def box_uv(ob, scale=0.1):
    me = ob.data
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        nx, ny, nz = (abs(c) for c in poly.normal)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ny >= nx and ny >= nz:
                u, w = co.x, co.z
            elif nx >= nz:
                u, w = co.y, co.z
            else:
                u, w = co.x, co.y
            uv.data[li].uv = (u / scale, w / scale)


def solidify(ob, t):
    m = ob.modifiers.new("dick", "SOLIDIFY")
    m.thickness = t
    m.offset = -1
    m.use_rim = True
    m.material_offset = 1
    m.material_offset_rim = 0
    m.use_even_offset = False
    m.thickness_clamp = 1.0
    apply_modifier(ob, m)


def raycaster(ob):
    me = ob.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons], all_triangles=False)


def to_gltf(v):
    return [round(float(v[0]), 5), round(float(v[2]), 5), round(float(-v[1]), 5)]


def zones(b, bvh):
    out = {}
    for name, zdef in b.p.get("zones", {}).items():
        side, a, z = zdef[:3]
        rot = zdef[3] if len(zdef) > 3 else 0
        if side in ("front", "back"):
            o = Vector((a, -1.0 if side == "front" else 1.0, z))
            d = Vector((0, 1 if side == "front" else -1, 0))
        else:
            o = Vector((-1.0 if side == "left" else 1.0, a, z))
            d = Vector((1 if side == "left" else -1, 0, 0))
        hit = bvh.ray_cast(o, d)
        if hit[0] is None:
            continue
        p, n = hit[0], hit[1]
        # Normale aus einer Ebene durch Nachbartreffer (einzelne Dreiecke nach dem Ausdünnen sind schief)
        pts = []
        for du in (-0.024, -0.012, 0.0, 0.012, 0.024):
            for dv in (-0.024, -0.012, 0.0, 0.012, 0.024):
                if side in ("front", "back"):
                    o2 = o + Vector((du, 0.0, dv))
                else:
                    o2 = o + Vector((0.0, du, dv))
                h2 = bvh.ray_cast(o2, d)
                if h2[0] is not None and (h2[0] - p).length < 0.06:
                    pts.append(np.array(h2[0]))
        if len(pts) >= 6:
            A = np.array(pts)
            _, _, vt = np.linalg.svd(A - A.mean(0))
            nn = Vector(vt[2])
            n = nn if nn.dot(n) >= 0 else -nn
        if n.dot(d) > 0:
            n = -n
        out[name] = {"position": to_gltf(p), "normal": to_gltf(n), "side": side}
        if rot:
            out[name]["drehung"] = rot  # Grad, in der Stoffebene (senkrechte Schriftzüge)
    return out


def cord(points, r, mat, name, res=3):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = res
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (*p, 1.0)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    mo = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(mo)
    bpy.data.objects.remove(ob)
    me.materials.append(mat)
    return mo


def cylinder(p0, p1, r, mat, name, seg=12):
    p0, p1 = Vector(p0), Vector(p1)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=(p1 - p0).length)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (p0 + p1) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(p1 - p0)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def details(b, garment, bvh, mats, lod="detail"):
    rack = lod == "rack"
    objs = []
    for d in list(b.p.get("details", [])) + (["knopf"] if hasattr(b, "quad_crown") else []):
        if d == "knopf":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12 if rack else 24, ring_count=6 if rack else 12, radius=1.0,
                                                 location=(0, 0, b.p["h"] + 0.0005))
            ob = bpy.context.active_object
            ob.name = "knopf"
            ob.scale = (0.0085, 0.0085, 0.0058)
            bpy.ops.object.transform_apply(scale=True)
            ob.data.materials.append(mats["stoff"])
            for pp in ob.data.polygons:
                pp.use_smooth = True
            objs.append(ob)
        if d == "kordeln":
            neck = b.p["neck"]
            for sx in (-1, 1):
                x0 = sx * 0.034
                pts = []
                zs = np.linspace(neck["c"][2] - neck["r"][2] * 0.93, -0.33, 22)
                for i, z in enumerate(zs):
                    x = x0 + sx * 0.012 * (i / len(zs)) ** 1.5
                    hit = bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
                    y = (hit[0].y if hit[0] is not None else -0.04) - 0.0042
                    pts.append((x, y, z))
                objs.append(cord(pts, 0.0028, mats["kordel"], f"kordel_{'l' if sx < 0 else 'r'}", 1 if rack else 3))
                e = pts[-1]
                objs.append(cylinder((e[0], e[1], e[2] + 0.004), (e[0], e[1], e[2] - 0.026), 0.0034, mats["metall"], f"spitze_{sx}"))
                s = pts[0]
                bpy.ops.mesh.primitive_torus_add(major_radius=0.0052, minor_radius=0.0014, major_segments=20, minor_segments=8,
                                                 location=(s[0], s[1] + 0.0015, s[2] + 0.004), rotation=(math.pi / 2, 0, 0))
                ro = bpy.context.active_object
                ro.name = f"oese_{sx}"
                ro.data.materials.append(mats["metall"])
                objs.append(ro)
        if d == "schirm":
            V, F, sm = b.brim_mesh(40, 8) if rack else b.brim_mesh(120, 40)
            me = bpy.data.meshes.new("schirm")
            me.from_pydata([tuple(v) for v in V], [], F)
            me.update()
            ob = bpy.data.objects.new("schirm", me)
            bpy.context.scene.collection.objects.link(ob)
            if b.p.get("naht"):
                bd = b.brim_dist
                # Rille am Ansatz zur Krone, Steppreihen parallel zur Außenkante (Shader, scharf)
                naht_attrs(ob, np.full(len(V), 0.72), bd[:, 1] + 0.0004, np.ones(len(V)), np.ones(len(V)), bd[:, 0])
            else:
                col = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
                col.data.foreach_set("color", np.stack([np.full(len(V), 0.72), np.zeros(len(V)), sm, np.ones(len(V))], 1).astype(np.float32).ravel())
                me.color_attributes.active_color = col
                box_uv(ob)
            me.materials.append(mats["stoff"])
            me.materials.append(mats["unterschirm"])
            # Normalen nach oben
            if np.mean([pp.normal.z for pp in me.polygons]) < 0:
                me.flip_normals()
            sol = ob.modifiers.new("s", "SOLIDIFY")
            sol.thickness = 0.0034
            sol.offset = -1
            sol.use_rim = True
            sol.material_offset = 1
            sol.material_offset_rim = 0
            apply_modifier(ob, sol)
            for pp in ob.data.polygons:
                pp.use_smooth = True
            objs.append(ob)
        if d == "schweissband":
            rx, ry = b.p["rx"] * 0.965, b.p["ry"] * 0.965
            bm = bmesh.new()
            n = 32 if rack else 72
            lo, hi = [], []
            # Band endet beidseits am Verschlussbogen hinten
            a_end = math.pi - math.asin(min(0.04 / b.p["rx"], 1.0))
            for i in range(n + 1):
                a = -a_end + 2 * a_end * i / n
                # folgt der Kronenunterkante (vorne tiefer gezogen beim gebogenen Schirm)
                zl = float(b.zcut(np.array(b.p["rx"] * math.sin(a)), np.array(-b.p["ry"] * math.cos(a)))) + 0.0015
                # Unterkante nach innen gekippt: von unten sieht man das Band als Ring in der Krone
                lo.append(bm.verts.new((rx * 0.93 * math.sin(a), -ry * 0.93 * math.cos(a), zl)))
                hi.append(bm.verts.new((rx * 0.99 * math.sin(a), -ry * 0.99 * math.cos(a), zl + 0.0245)))
            for i in range(n):
                j = i + 1
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            me = bpy.data.meshes.new("schweissband")
            bm.to_mesh(me)
            bm.free()
            ob = bpy.data.objects.new("schweissband", me)
            bpy.context.scene.collection.objects.link(ob)
            if b.p.get("naht"):
                V = np.array([v.co for v in me.vertices])
                nv = len(V)
                # Ripsband (Rippen-Normalmap), mit derselben Steppnaht wie die Kronenunterkante angenäht
                zl_v = np.array([float(b.zcut(np.array(v[0] / 0.965), np.array(v[1] / 0.965))) for v in V]) + 0.0015
                naht_attrs(ob, np.full(nv, 0.85), np.ones(nv), np.ones(nv), np.abs(zl_v + 0.0245 - V[:, 2]) + 0.0009, np.ones(nv), rib=np.ones(nv))
            sol = ob.modifiers.new("s", "SOLIDIFY")
            sol.thickness = 0.0015
            apply_modifier(ob, sol)
            me = ob.data
            me.materials.append(mats["band"])
            for p in me.polygons:
                p.use_smooth = True
            objs.append(ob)
        if d == "riemen":
            # Riemen liegt innen hinter dem Rückenbogen, Schnalle sitzt im Bogen an der Kronenkante
            p = b.p
            n = 12 if rack else 28
            bm = bmesh.new()
            rows = []
            xs = np.linspace(-0.042, 0.042, n)
            for zz, sg in ((0.003, 1), (0.016, -1)):
                row = []
                for x in xs:
                    # mindestens 2 mm hinter dem Rückenbogen, Enden abgerundet (scheinen nicht durch)
                    yy = p["ry"] * math.sqrt(max(1 - (x / p["rx"]) ** 2, 0)) - b.thickness - 0.0022
                    ein = 0.0035 * float(np.clip((abs(x) / 0.042 - 0.8) / 0.2, 0, 1)) ** 2
                    row.append(bm.verts.new((float(x), yy, zz + sg * ein)))
                rows.append(row)
            for i in range(n - 1):
                bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
            me = bpy.data.meshes.new("riemen")
            bm.to_mesh(me)
            bm.free()
            ob = bpy.data.objects.new("riemen", me)
            bpy.context.scene.collection.objects.link(ob)
            V = np.array([v.co for v in me.vertices])
            if b.p.get("naht"):
                # Steppnaht 1,5 mm neben beiden Riemenkanten
                dk = np.minimum(np.abs(V[:, 2] - 0.003), np.abs(V[:, 2] - 0.016))
                naht_attrs(ob, np.full(len(V), 0.9), np.ones(len(V)), dk, np.ones(len(V)), np.ones(len(V)))
            else:
                col = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
                sm = np.clip(np.exp(-((np.abs(V[:, 2] - 0.0095) - 0.0045) / 0.0009) ** 2) * 0.8, 0, 1)
                col.data.foreach_set("color", np.stack([np.full(len(V), 0.9), np.zeros(len(V)), sm, np.ones(len(V))], 1).astype(np.float32).ravel())
                me.color_attributes.active_color = col
                box_uv(ob)
            me.materials.append(mats["stoff"])
            sol = ob.modifiers.new("s", "SOLIDIFY")
            sol.thickness = 0.0016
            sol.offset = -1
            sol.use_rim = True
            apply_modifier(ob, sol)
            for pp in ob.data.polygons:
                pp.use_smooth = True
            objs.append(ob)
            bx = 0.012
            by = p["ry"] * math.sqrt(1 - (bx / p["rx"]) ** 2) - b.thickness + 0.0004
            w2, h0, h1 = 0.0075, 0.0018, 0.0175
            corners = [(bx - w2, h0), (bx + w2, h0), (bx + w2, h1), (bx - w2, h1)]
            for i in range(4):
                a0, a1 = corners[i], corners[(i + 1) % 4]
                objs.append(cylinder((a0[0], by, a0[1]), (a1[0], by, a1[1]), 0.0016, mats["metall"], f"schnalle_{i}", 8))
            objs.append(cylinder((bx, by, h0), (bx, by, h1), 0.0013, mats["metall"], "schnalle_steg", 8))
    return objs


def assign_cap_materials(ob, b):
    """Unterseite des Schirms bekommt eigenes Material (Index 2)."""
    me = ob.data
    for poly in me.polygons:
        c = poly.center
        if poly.material_index == 0 and c.z < 0.01 and -c.y > b.p["ry"] * 0.9 and poly.normal.z < -0.3:
            poly.material_index = 2


def smoothstep_f(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def blende(b, mats):
    """Dunkle Innenblende in der Mittelebene eines Oberteils: verhindert den Durchblick
    von Ärmel zu Ärmel (in der Seitenansicht), ist von außen sonst nie sichtbar."""
    p = b.p
    bm = bmesh.new()
    zt = float(b.S(np.array(0.0))) - 0.05
    zb = p["hem"] + 0.06
    if p.get("koerper"):
        # im Körperinneren bleiben: Tiefe folgt der Körperform, endet über dem Körperende
        import koerper
        zb = max(zb, koerper.RUMPF[-1][0] + 0.04)
        zs = np.linspace(zb, zt, 12)
        front = [bm.verts.new((0.0, -float(koerper.T(z)) * 0.8, float(z))) for z in zs]
        back = [bm.verts.new((0.0, float(koerper.T(z)) * 0.8, float(z))) for z in zs]
        for i in range(len(zs) - 1):
            bm.faces.new((front[i], back[i], back[i + 1], front[i + 1]))
    else:
        t = p["t"] * 0.72
        vs = [bm.verts.new((0.0, -t, zb)), bm.verts.new((0.0, t, zb)), bm.verts.new((0.0, t, zt)), bm.verts.new((0.0, -t, zt))]
        bm.faces.new(vs)
    me = bpy.data.meshes.new("blende")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("blende", me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mats["innen"])
    col = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    col.data.foreach_set("color", np.tile([0.3, 0, 0, 1], len(me.vertices)).astype(np.float32))
    me.color_attributes.active_color = col
    box_uv(ob)
    return ob


def hanger_for(b, garment_top):
    """Holzbügel passend zur Schulterlinie des Schnitts + Metallhaken (getrennte Objekte)."""
    wood = material("holz", (0.32, 0.18, 0.09), 0.45)
    metal = bpy.data.materials.get("metall")
    xb = min(0.205, b.p["sleeve"][0][0] - 0.01)
    pts = []
    sch = [(x, z) for x, z in b.p.get("_schulter", []) if z is not None]
    for i in range(41):
        x = -xb + 2 * xb * i / 40
        if sch:
            # Bügel liegt auf der Schulterlinie der (unsichtbaren) Körperform, unter dem Stoff
            xs, zs = zip(*sch)
            z = float(np.interp(x, xs, zs)) - 0.012
            # in der Halsöffnung tiefer: der Stab verschwindet hinter dem vorderen Ausschnitt
            z -= 0.022 * float(smoothstep_f(0.1, 0.0, abs(x)))
        else:
            z = float(b.S(np.array(x))) - 0.021
        pts.append((x, 0.0, z))
    bu = cord(pts, 0.0085, wood, "buegel", 2)
    bu.data.transform(__import__("mathutils").Matrix.Diagonal((1, 0.62, 1, 1)))
    z0 = pts[20][2]
    ztop = max(garment_top + 0.05, 0.16)
    hy = b.p.get("hook_y", 0.0)
    if hy:
        ztop = max(ztop, 0.17)
    hk = []
    for i in range(48):
        t = i / 47
        if t < 0.65:
            s = t / 0.65
            # vom Bügel sanft nach vorn abknicken, dann senkrecht nach oben
            yy = hy * smoothstep_f(0.0, 0.25, s)
            hk.append((0.0, yy, z0 + s * (ztop - z0)))
        else:
            a = (t - 0.65) / 0.35 * math.pi * 1.25
            hk.append((0.021 * math.sin(a), hy, ztop + 0.021 * (1 - math.cos(a))))
    ha = cord(hk, 0.0019, metal, "haken", 1)
    for ob in (bu, ha):
        for p in ob.data.polygons:
            p.use_smooth = True
    return [bu, ha]


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False)


def preview(objs, path, color):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 600
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.92, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sc.world = w
    ld = bpy.data.lights.new("k", "AREA")
    ld.energy = 120
    ld.size = 1.5
    lo = bpy.data.objects.new("k", ld)
    sc.collection.objects.link(lo)
    lo.location = (0.8, -1.4, 0.8)
    lo.rotation_euler = (math.radians(60), 0, math.radians(30))
    stoff = bpy.data.materials.get("stoff")
    stoff.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hex2rgb(color), 1)
    # Kopien für Front / 45° / Profil / Rücken nebeneinander
    group = []
    bpy.context.view_layer.update()
    bb0 = np.array([[*(o.matrix_world @ Vector(v))] for o in objs for v in o.bound_box])
    spacing = (bb0[:, 0].max() - bb0[:, 0].min()) * 1.12
    for k, ang in enumerate((0, 45, 90, 180)):
        for o in objs:
            c = o.copy()
            c.data = o.data
            sc.collection.objects.link(c)
            c.rotation_mode = "XYZ"
            c.rotation_euler = (0, 0, math.radians(ang))
            c.location = ((k - 1.5) * spacing, 0, 0)
            group.append(c)
    for o in sc.objects:
        if o not in group and o.type == "MESH":
            o.hide_render = True
    bpy.context.view_layer.update()
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    bb = np.array([[*(o.matrix_world @ Vector(v))] for o in group for v in o.bound_box])
    cam.ortho_scale = max(np.ptp(bb[:, 0]), np.ptp(bb[:, 2]) * 2) * 1.08
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    co.location = (bb[:, 0].mean(), -3, bb[:, 2].mean())
    co.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = co
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def netz_objekt(b, lod):
    """Grundschnitte mit eigenem Quad-Netz je LOD (Beanie): Netz mit Windung nach außen, UV je Ecke
    (Maschen laufen entlang der Rippen), Vertexfarbe R = Verdeckung (Strahlen) x Rillen, G/B frei, A = 1."""
    V, F, UV, rille = b.netz(lod)
    me = bpy.data.meshes.new("stoff")
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    me.update()
    ob = bpy.data.objects.new("stoff", me)
    bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="UVMap")
    flat = [c for poly in UV for c in poly]
    uv.data.foreach_set("uv", np.array(flat, dtype=np.float32).ravel())
    ao = ao_rays(ob, 14, 0.04)
    # Rillen im Rippstrick liegen im Schatten der Grate
    ao = np.clip(ao * (1 - 0.62 * rille), 0.25, 1)
    col = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    n = len(V)
    col.data.foreach_set("color", np.stack([ao, np.zeros(n), np.zeros(n), np.ones(n)], 1).astype(np.float32).ravel())
    me.color_attributes.active_color = col
    return ob


def build(name, outdir, lods, prev=None, color="#21254b"):
    reset()
    b = bases.get(name)
    if hasattr(b, "netz"):
        vol = origin = h = None
    else:
        vol, origin, h = evaluate_volume(b)
    mats = {
        "stoff": material("stoff", (0.8, 0.8, 0.8), 0.9, 0, 0.6),
        "innen": material("innen", (0.5, 0.5, 0.5), 0.95),
        "unterschirm": material("unterschirm", (0.5, 0.5, 0.5), 0.9),
        "kordel": material("kordel", (0.8, 0.8, 0.8), 0.8),
        "metall": material("metall", (0.85, 0.85, 0.86), 0.25, 1.0),
        "band": material("band", (0.12, 0.12, 0.13), 0.9),
    }
    if hasattr(b, "netz"):
        base_ob = None  # Netz entsteht je LOD in netz_objekt()
    elif hasattr(b, "quad_crown"):
        Vq, Fq = b.quad_crown()
        base_ob = mesh_from_quad(b.kind, Vq, Fq)
    else:
        base_ob = mesh_from_volume(b, vol, origin, h)
    if base_ob is not None:
        base_ob.data.name = "stoff"
    info = {"base": name, "kind": b.kind, "lods": {}}
    if b.kind == "cap":
        info["cap"] = {k: round(float(b.p[k]), 4) for k in ("rx", "ry", "h", "bend", "front", "pw")}
        info["cap"]["cut_back"] = round(float(b.p.get("cut_back", 0.03)), 4)
    if b.p.get("naht"):
        info["naht"] = b.p["naht"]
    for lod in lods:
        if base_ob is None:
            ob = netz_objekt(b, lod)
        else:
            ob = base_ob.copy()
            ob.data = base_ob.data.copy()
            bpy.context.scene.collection.objects.link(ob)
            ob.name = "stoff"
            decimate(ob, TARGET_TRIS[lod] / 2.1 * (0.62 if b.kind == "cap" else 1.0), b if lod == "detail" else None)
            drape(ob, b)
            vertex_attributes(ob, b, vol, origin, h)
            box_uv(ob)
        if b.p.get("naht"):
            me = ob.data
            ao = np.array([c.color[0] for c in me.color_attributes["Color"].data])
            bmx = bmesh.new()
            bmx.from_mesh(me)
            bnd = [vv.index for vv in bmx.verts if vv.is_boundary]
            bmx.free()
            nv = len(me.vertices)
            naht_attrs(ob, ao, np.ones(nv), np.ones(nv), edge_distance(ob, bnd), np.ones(nv))
        for m in ("stoff", "innen", "unterschirm"):
            ob.data.materials.append(mats[m])
        solidify(ob, b.thickness)
        for p in ob.data.polygons:
            p.use_smooth = True
        bvh = raycaster(ob)
        det = details(b, ob, bvh, mats, lod)
        if b.kind == "top":
            top = max(v.co.z for v in ob.data.vertices)
            det += hanger_for(b, top)
            det.append(blende(b, mats))
        objs = [ob] + det
        fn = f"{name}.glb" if lod == "detail" else f"{name}-{lod}.glb"
        export(objs, os.path.join(outdir, fn))
        tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        info["lods"][lod] = {"file": fn, "tris": tris}
        if lod == "detail" or len(lods) == 1:
            info["zones"] = zones(b, bvh)
            bb = np.array([to_gltf(v.co) for o in objs for v in o.data.vertices])
            info["bbox"] = {"min": [round(float(c), 5) for c in bb.min(0)], "max": [round(float(c), 5) for c in bb.max(0)]}
            if prev:
                preview(objs, prev, color)
        for o in objs:
            if o is not ob:
                o.hide_set(True)
        ob.hide_set(True)
    with open(os.path.join(outdir, f"{name}.json"), "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "zones"}), "Zonen:", list(info.get("zones", {})))


# ---------------------------------------------------------------- klassisch modellierte Grundschnitte (Quad-Netz)
NAHT_SKALA = 0.06  # Abstände werden durch diese Länge geteilt (1 = weit weg)


def mesh_from_quad(name, V, F, aussen=()):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("stoff", me)
    bpy.context.scene.collection.objects.link(ob)
    v = np.array([vv.co for vv in me.vertices])
    n = np.array([vv.normal for vv in me.vertices])
    radial = v.copy()
    radial[:, 2] = 0
    # Normalen nach außen (vom Rumpf weg)
    if np.mean(np.sum(n[:, :2] * radial[:, :2], 1) > 0) < 0.5:
        me.flip_normals()
    if len(aussen):
        # umgelegte Lagen einzeln ausrichten: Vorderseite weg von der Körperachse und nach oben
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        flip = []
        for fi in aussen:
            f = bm.faces[fi]
            c = f.calc_center_median()
            ref = Vector((c.x, c.y, 0.0)).normalized() + Vector((0, 0, 0.5))
            if f.normal.dot(ref) < 0:
                flip.append(f)
        bmesh.ops.reverse_faces(bm, faces=flip)
        bm.to_mesh(me)
        bm.free()
    return ob


def ao_rays(ob, n_dirs=14, dist=0.05):
    me = ob.data
    bvh = raycaster(ob)
    gold = math.pi * (3 - math.sqrt(5))
    loc = []
    for i in range(n_dirs):
        zc = 1 - (i + 0.5) / n_dirs
        r = math.sqrt(1 - zc * zc)
        loc.append((r * math.cos(gold * i), r * math.sin(gold * i), zc))
    ao = np.ones(len(me.vertices))
    for vi, vv in enumerate(me.vertices):
        nrm = vv.normal
        t1 = nrm.orthogonal().normalized()
        t2 = nrm.cross(t1)
        o = vv.co + nrm * 0.0012
        occ = 0.0
        wsum = 0.0
        for (a, b_, c) in loc:
            d = t1 * a + t2 * b_ + nrm * c
            hit = bvh.ray_cast(o, d, dist)
            w = c
            wsum += w
            if hit[0] is not None:
                occ += w * (1 - hit[3] / dist)
        ao[vi] = 1 - occ / wsum
    return ao


def add_pocket(ob, b, lod):
    """Kängurutasche als eigene Stofflage, auf den gefallenen Rumpf projiziert."""
    import quad
    pts, F, kanten = quad.pocket_grid(b.p, lod == "detail")
    bvh = raycaster(ob)
    B2 = quad.Builder()
    B2.edges["tasche"] = set()
    sewn = {i for lst in kanten["naht"] for i in lst}
    nx = int(round(math.sqrt(len(pts))))
    for i, (x, z) in enumerate(pts):
        hit = bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
        y = hit[0].y if hit[0] is not None else -b.tz(z)
        B2.v((x, y, z))
    for f in F:
        B2.quad(*f)
    for lst in kanten["naht"]:
        B2.tag("tasche", lst)
    for lst in kanten["offen"]:
        B2.tag("saum", lst)
    dist = B2.distances(["tasche", "saum"])
    V = np.array(B2.V)
    # aufgesetzt: Nahtkanten liegen auf, die Fläche wölbt sich leicht ab
    lift = 0.0012 + 0.0038 * np.clip(dist["tasche"] / 0.02, 0, 1)
    # Eingriff steht ab: die offene Kante hebt sich, darunter entsteht ein Schattenspalt
    lift = lift + 0.0085 * (1 - quad.smoothstep(0.0, 0.035, dist["saum"])) * np.clip(dist["tasche"] / 0.012, 0, 1)
    V[:, 1] -= lift
    del nx, sewn
    return V, B2.F, dist


def build_quad(name, outdir, lods, prev=None, color="#21254b"):
    import quad
    reset()
    b = bases.get(name)
    mats = {
        "stoff": material("stoff", (0.8, 0.8, 0.8), 0.9, 0, 0.6),
        "innen": material("innen", (0.5, 0.5, 0.5), 0.95),
        "unterschirm": material("unterschirm", (0.5, 0.5, 0.5), 0.9),
        "kordel": material("kordel", (0.8, 0.8, 0.8), 0.8),
        "metall": material("metall", (0.85, 0.85, 0.86), 0.25, 1.0),
        "band": material("band", (0.12, 0.12, 0.13), 0.9),
    }
    info = {"base": name, "kind": b.kind, "lods": {}, "naht": b.p.get("naht", {})}
    for lod in lods:
        g = quad.build_top(b, lod)
        ob = mesh_from_quad("stoff", g["V"], g["F"], g.get("aussen", ()))
        if b.p.get("koerper"):
            drape_koerper(ob, b, g)
        else:
            drape(ob, b)
        me = ob.data
        nv = len(me.vertices)
        rib, dick = g["rib"], g["dick"]
        dG, dT, dH = g["dist"]["rille"], g["dist"]["stepp"], g["dist"]["saum"]
        dP = np.ones(nv)
        if b.p.get("pocket"):
            PV, PF, pd = add_pocket(ob, b, lod)
            bm = bmesh.new()
            bm.from_mesh(me)
            nv0 = len(bm.verts)
            pv = [bm.verts.new(tuple(p)) for p in PV]
            for f in PF:
                bm.faces.new([pv[i] for i in f])
            bm.to_mesh(me)
            bm.free()
            # Tasche zeigt nach vorne
            for poly in me.polygons:
                if poly.vertices[0] >= nv0 and poly.normal.y > 0:
                    poly.flip()
            me.update()
            k = len(PV)
            rib = np.concatenate([rib, np.zeros(k)])
            dick = np.concatenate([dick, np.where(pd["saum"] < 0.02, 1.0, 0.0)])
            dG = np.concatenate([dG, np.ones(k)])
            dT = np.concatenate([dT, np.ones(k)])
            dH = np.concatenate([dH, pd["saum"]])
            dP = np.concatenate([dP, pd["tasche"]])
        ao = ao_rays(ob, 14 if lod == "detail" else 8)
        ao = np.clip(0.25 + 0.75 * ao, b.p.get("ao_min", 0.5), 1)
        col = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        sc = NAHT_SKALA
        data = np.stack([ao, rib, np.clip(dG / sc, 0, 1), np.clip(dT / sc, 0, 1)], 1).astype(np.float32)
        col.data.foreach_set("color", data.ravel())
        me.color_attributes.active_color = col
        box_uv(ob)
        uv2 = me.uv_layers.new(name="naht")
        nh = np.clip(dH / sc, 0, 1)
        npk = np.clip(dP / sc, 0, 1)
        lv = np.zeros(len(me.loops), dtype=int)
        me.loops.foreach_get("vertex_index", lv)
        uv2.data.foreach_set("uv", np.stack([nh[lv], npk[lv]], 1).astype(np.float32).ravel())
        me.uv_layers.active = me.uv_layers["UVMap"]
        for m in ("stoff", "innen", "unterschirm"):
            me.materials.append(mats[m])
        vg = ob.vertex_groups.new(name="dick")
        for i in np.nonzero(dick > 0.5)[0]:
            vg.add([int(i)], 1.0, "REPLACE")
        sol = ob.modifiers.new("dick", "SOLIDIFY")
        sol.thickness = b.thickness * 2
        sol.offset = -1
        sol.use_rim = True
        sol.material_offset = 1
        sol.material_offset_rim = 0
        sol.vertex_group = "dick"
        sol.thickness_vertex_group = 0.5
        apply_modifier(ob, sol)
        for poly in ob.data.polygons:
            poly.use_smooth = True
        bvh = raycaster(ob)
        det = details_quad(b, ob, g, mats, lod)
        top = max(v.co.z for v in ob.data.vertices if abs(v.co.x) < 0.2 and v.co.y < 0.06)
        det += hanger_for(b, top)
        det.append(blende(b, mats))
        objs = [ob] + det
        fn = f"{name}.glb" if lod == "detail" else f"{name}-{lod}.glb"
        export(objs, os.path.join(outdir, fn))
        tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        info["lods"][lod] = {"file": fn, "tris": tris}
        if lod == "detail" and b.kind == "top":
            info["projektion"] = umriss_masken(ob, outdir, name)
        if lod == "detail" or len(lods) == 1:
            info["zones"] = zones(b, bvh)
            bb = np.array([to_gltf(v.co) for o in objs for v in o.data.vertices])
            info["bbox"] = {"min": [round(float(c), 5) for c in bb.min(0)], "max": [round(float(c), 5) for c in bb.max(0)]}
            if prev:
                preview(objs, prev, color)
        for o in objs:
            o.hide_set(True)
    with open(os.path.join(outdir, f"{name}.json"), "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "zones"}), "Zonen:", list(info.get("zones", {})))


# Rahmen der Projektionsbilder (Meter, Blender-Koordinaten): x links/rechts, z oben/unten, 2 mm je Pixel
PROJ = {"x0": -0.65, "x1": 0.65, "z0": 0.3, "z1": -1.05, "px": 0.002}


def umriss_masken(ob, outdir, name):
    """Umriss des Stoffs von vorn und von hinten (orthografisch) als Maske für die Katalogprojektion.
    Vorn: Spalte wächst mit x. Hinten (Blick von hinten): Spalte wächst mit -x."""
    from PIL import Image, ImageDraw

    me = ob.data
    V = np.array([v.co for v in me.vertices])
    W = int(round((PROJ["x1"] - PROJ["x0"]) / PROJ["px"]))
    H = int(round((PROJ["z0"] - PROJ["z1"]) / PROJ["px"]))
    out = {}
    for seite, sx in (("vorne", 1.0), ("hinten", -1.0)):
        im = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(im)
        col = ((sx * V[:, 0] - PROJ["x0"]) / PROJ["px"])
        row = ((PROJ["z0"] - V[:, 2]) / PROJ["px"])
        for poly in me.polygons:
            vs = list(poly.vertices)
            dr.polygon([(float(col[k]), float(row[k])) for k in vs], fill=255)
        fn = f"{name}-maske-{seite}.png"
        im.save(os.path.join(outdir, fn))
        out[seite] = fn
    return dict(PROJ, **out)


def mesh_obj(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = smooth
    return ob


def reissverschluss(b, garment, mats, rack, zp):
    """Reißverschluss vorne Mitte: Band, Zahnreihe, Schieber mit Zipper. Folgt der Oberfläche per Strahl."""
    bvh = raycaster(garment)
    zt = mats["metall"] if zp.get("metall", True) else mats["band"]
    z_lo = zp.get("z0", b.p["hem"] + 0.004)
    z_hi = zp.get("z1")
    step = 0.012 if rack else 0.0032
    pts = []
    z = z_lo
    top_auto = z_hi is None
    while True:
        hit = bvh.ray_cast(Vector((0.0, -1.0, z)), Vector((0, 1, 0)))
        if hit[0] is None or (top_auto and hit[0].y > -0.03):
            break
        n = hit[1] if hit[1].dot(Vector((0, -1, 0))) > 0 else -hit[1]
        pts.append((np.array(hit[0]), np.array(n)))
        z += step
        if z_hi is not None and z > z_hi:
            break
    if len(pts) < 3:
        return []
    objs = []
    # Band (Stoffband, 2,4 cm)
    V, F = [], []
    for i, (P, n) in enumerate(pts):
        ax = np.array([1.0, 0.0, 0.0])
        ax = ax - n * ax.dot(n)
        ax /= np.linalg.norm(ax)
        for sx in (-1, 1):
            V.append(P + n * 0.0009 + ax * sx * zp.get("band", 0.012))
        if i:
            a = 2 * (i - 1)
            F.append((a, a + 1, a + 3, a + 2))
    objs.append(mesh_obj("zip_band", V, F, mats["band"], smooth=True))
    # Zähne
    V, F = [], []
    tw, th = 0.0042, 0.0026
    if rack:
        for i, (P, n) in enumerate(pts):
            ax = np.array([1.0, 0.0, 0.0]) - n * n[0]
            ax /= np.linalg.norm(ax)
            for sx, hh in ((-1, 0.0012), (-0.5, th), (0.5, th), (1, 0.0012)):
                V.append(P + n * hh + ax * sx * tw)
            if i:
                a = 4 * (i - 1)
                for k in range(3):
                    F.append((a + k, a + k + 1, a + k + 5, a + k + 4))
    else:
        for i in range(len(pts) - 1):
            P, n = pts[i]
            Pn = pts[i + 1][0]
            t = Pn - P
            t /= np.linalg.norm(t)
            ax = np.cross(t, n)
            ax /= np.linalg.norm(ax)
            off = ax * (0.0009 if i % 2 else -0.0009)
            c = P + n * 0.0016 + off
            hx, ht, hn = tw * 0.72, step * 0.36, th * 0.55
            base = len(V)
            for dx in (-1, 1):
                for dt in (-1, 1):
                    for dn in (-1, 1):
                        V.append(c + ax * dx * hx + t * dt * ht + n * dn * hn)
            # Würfel: Indizes (dx,dt,dn) -> base + (dx>0)*4 + (dt>0)*2 + (dn>0)
            q = lambda a, bb, cc: base + a * 4 + bb * 2 + cc
            F += [(q(0, 0, 1), q(1, 0, 1), q(1, 1, 1), q(0, 1, 1)), (q(0, 0, 0), q(0, 1, 0), q(1, 1, 0), q(1, 0, 0)),
                  (q(0, 0, 0), q(1, 0, 0), q(1, 0, 1), q(0, 0, 1)), (q(0, 1, 0), q(0, 1, 1), q(1, 1, 1), q(1, 1, 0)),
                  (q(0, 0, 0), q(0, 0, 1), q(0, 1, 1), q(0, 1, 0)), (q(1, 0, 0), q(1, 1, 0), q(1, 1, 1), q(1, 0, 1))]
    objs.append(mesh_obj("zip_zaehne", V, F, zt))
    # Schieber oben mit Zipper (hängt nach unten)
    P, n = pts[int(len(pts) * zp.get("schieber", 1.0)) - 1]
    t = np.array([0.0, 0.0, 1.0])
    ax = np.array([1.0, 0.0, 0.0])
    sv, sf = [], []

    def quader(c, a, bq, cq, base_n):
        base = len(sv)
        for dx in (-1, 1):
            for dt in (-1, 1):
                for dn in (-1, 1):
                    sv.append(c + ax * dx * a + t * dt * bq + base_n * dn * cq)
        q = lambda a1, b1, c1: base + a1 * 4 + b1 * 2 + c1
        sf.extend([(q(0, 0, 1), q(1, 0, 1), q(1, 1, 1), q(0, 1, 1)), (q(0, 0, 0), q(0, 1, 0), q(1, 1, 0), q(1, 0, 0)),
                   (q(0, 0, 0), q(1, 0, 0), q(1, 0, 1), q(0, 0, 1)), (q(0, 1, 0), q(0, 1, 1), q(1, 1, 1), q(1, 1, 0)),
                   (q(0, 0, 0), q(0, 0, 1), q(0, 1, 1), q(0, 1, 0)), (q(1, 0, 0), q(1, 1, 0), q(1, 1, 1), q(1, 0, 1))])

    quader(P + n * 0.0038 - t * 0.008, 0.0058, 0.0095, 0.0022, n)
    quader(P + n * 0.0062 - t * 0.029, 0.0036, 0.0125, 0.0007, n)
    objs.append(mesh_obj("zip_schieber", sv, sf, zt))
    return objs


def details_quad(b, garment, g, mats, lod):
    rack = lod == "rack"
    objs = []
    if "kordeln" in b.p.get("details", []) and g["info"].get("oesen"):
        bvh = raycaster(garment)
        me = garment.data
        for k, (vi_in, vi_edge) in enumerate(g["info"]["oesen"]):
            pin = me.vertices[vi_in].co
            pe = me.vertices[vi_edge].co
            s = pin * 0.6 + pe * 0.4
            sx = 1 if s.x > 0 else -1
            pts = []
            zs = np.linspace(s.z, b.p.get("kordel_z", -0.33), 24)
            for i, z in enumerate(zs):
                x = s.x + sx * 0.012 * (i / len(zs)) ** 1.5
                hit = bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
                y = (hit[0].y if hit[0] is not None else s.y) - 0.0047
                pts.append((x, min(y, s.y - 0.002) if i == 0 else y, z))
            objs.append(cord(pts, 0.0042, mats["kordel"], f"kordel_{k}", 1 if rack else 3))
            e = pts[-1]
            objs.append(cylinder((e[0], e[1], e[2] + 0.004), (e[0], e[1], e[2] - 0.026), 0.0034, mats["metall"], f"spitze_{k}"))
            st = pts[0]
            bpy.ops.mesh.primitive_torus_add(major_radius=0.0052, minor_radius=0.0014, major_segments=20, minor_segments=8,
                                             location=(st[0], st[1] + 0.0012, st[2] + 0.003), rotation=(math.pi / 2, 0, 0))
            ro = bpy.context.active_object
            ro.name = f"oese_{k}"
            ro.data.materials.append(mats["metall"])
            objs.append(ro)
    if "knoepfe" in b.p.get("details", []):
        bvh = raycaster(garment)
        zn = g["info"]["neck_front_z"]
        for k, dz in enumerate((0.03, 0.068, 0.106)):
            hit = bvh.ray_cast(Vector((0.0, -1.0, zn - dz)), Vector((0, 1, 0)))
            if hit[0] is None:
                continue
            n = hit[1] if hit[1].y < 0 else -hit[1]
            P = hit[0]
            ob = cylinder(P + n * 0.0006, P + n * 0.0032, 0.0056, mats["band"], f"knopf_{k}", 10 if rack else 20)
            objs.append(ob)
    if "schulterklappen" in b.p.get("details", []):
        # Schulterklappe: Stoffstreifen auf der Schulternaht, außen angenäht, innen mit Knopf
        bvh = raycaster(garment)
        for sx in (-1, 1):
            V, F = [], []
            xs = np.linspace(0.095, b.p["w"] - 0.005, 6 if rack else 12)
            for i, x in enumerate(xs):
                hit = bvh.ray_cast(Vector((sx * x, 0.0, 0.5)), Vector((0, 0, -1)))
                if hit[0] is None:
                    continue
                P = np.array(hit[0])
                n = np.array(hit[1]) if hit[1].z > 0 else -np.array(hit[1])
                tip = 1.0 - 0.45 * max(0.0, 1 - i / 2.5)  # zur Halsseite spitz zulaufend
                for sy in (-1, 1):
                    V.append(P + n * 0.0022 + np.array([0, sy * 0.017 * tip, 0]))
                if len(V) >= 4:
                    a = len(V) - 4
                    F.append((a, a + 1, a + 3, a + 2))
            if len(F) > 1:
                ob = mesh_obj(f"klappe_{sx}", V, F, mats["stoff"], smooth=True)
                sol = ob.modifiers.new("s", "SOLIDIFY")
                sol.thickness = 0.0025
                apply_modifier(ob, sol)
                objs.append(ob)
                P0 = (np.array(V[0]) + np.array(V[1])) / 2
                objs.append(cylinder(P0 + np.array([sx * 0.012, 0, 0.0022]), P0 + np.array([sx * 0.012, 0, 0.0045]), 0.0048, mats["band"], f"klappenknopf_{sx}", 10 if rack else 16))
    zp = b.p.get("zip")
    if zp:
        objs += reissverschluss(b, garment, mats, rack, zp if isinstance(zp, dict) else {})
    return objs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("outdir")
    ap.add_argument("--lod", default="both")
    ap.add_argument("--preview")
    ap.add_argument("--color", default="#21254b")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    if getattr(bases.get(a.base), "quad", False):
        build_quad(a.base, a.outdir, ["detail", "rack"] if a.lod == "both" else [a.lod], a.preview, a.color)
    else:
        build(a.base, a.outdir, ["detail", "rack"] if a.lod == "both" else [a.lod], a.preview, a.color)
