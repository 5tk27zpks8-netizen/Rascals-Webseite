"""Sammelt <base>.json aus dem Modellordner in eine Datei und prüft Budgets.
Aufruf: python3 collect_bases.py MODELLDIR OUT.json"""
import json
import os
import sys

src, out = sys.argv[1], sys.argv[2]
res = {}
problems = []
for f in sorted(os.listdir(src)):
    if not f.endswith(".json"):
        continue
    d = json.load(open(os.path.join(src, f)))
    res[d["base"]] = d
    for lod, l in d["lods"].items():
        size = os.path.getsize(os.path.join(src, l["file"])) if os.path.exists(os.path.join(src, l["file"])) else 0
        l["bytes"] = size
        limit = 60000 if lod == "detail" else 12000
        if l["tris"] > limit:
            problems.append(f"{d['base']} {lod}: {l['tris']} Dreiecke > {limit}")
        if size > 1.5 * 1024 * 1024:
            problems.append(f"{d['base']} {lod}: {size / 1048576:.2f} MB > 1,5 MB")
with open(out, "w") as fh:
    json.dump(res, fh, indent=1)
for b, d in res.items():
    print(f"{b:24s} " + "  ".join(f"{k}: {v['tris']:>6} Dr. {v['bytes'] / 1024:>6.0f} KB" for k, v in d["lods"].items()))
print(f"{len(res)} Grundmodelle -> {out}")
if problems:
    print("BUDGET:", *problems, sep="\n  ")
    sys.exit(1)
