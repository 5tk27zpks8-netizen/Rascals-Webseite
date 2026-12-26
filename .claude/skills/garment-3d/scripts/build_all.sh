#!/usr/bin/env bash
# Baut Grundmodelle (Standard: alle in bases.py), den Bügel, komprimiert mit meshopt und sammelt bases.json.
# Aufruf aus teamshop-3d/:  bash ../.claude/skills/garment-3d/scripts/build_all.sh [BASE ...]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY=${BPY:-/opt/tools/bpyenv/bin/python}
OUT=public/modelle
RAW=${RAW_DIR:-.modelle-roh}
mkdir -p "$OUT" "$RAW"
if [ $# -eq 0 ]; then
  set -- $("$PY" -c "import sys; sys.path.insert(0,'$HERE'); import bases; print(' '.join(bases.BASES))")
fi
for b in "$@"; do
  echo "== $b"
  "$PY" "$HERE/build_base.py" "$b" "$RAW" 2>&1 | grep -E '^\{|Fehler|Error|Traceback|Stoff-Fall' || true
done
for f in "$RAW"/*.glb; do
  n=$(basename "$f")
  if [ ! -f "$OUT/$n" ] || [ "$f" -nt "$OUT/$n" ]; then
    npx --no-install gltf-transform meshopt "$f" "$OUT/$n" >/dev/null
  fi
done
cp "$RAW"/*.json "$OUT/" 2>/dev/null || true
python3 "$HERE/collect_bases.py" "$OUT" src/data/bases.json
