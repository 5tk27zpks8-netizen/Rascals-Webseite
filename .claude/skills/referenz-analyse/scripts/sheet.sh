#!/usr/bin/env bash
# Kontaktbogen eines Übergangs: START (s), DAUER (s), Ausgabe, fps, Spalten.
set -euo pipefail
v="$1"; start="$2"; dur="$3"; out="$4"; fps="${5:-50}"; cols="${6:-5}"
crop=$("$(dirname "$0")/crop.sh" "$v")
n=$(python3 -c "import math;print(max(1,math.ceil($dur*$fps)))")
rows=$(python3 -c "import math;print(math.ceil($n/$cols))")
ffmpeg -nostdin -v error -y -ss "$start" -t "$dur" -i "$v" -vf "fps=$fps,$crop,scale=380:-2,drawtext=text='%{pts\:flt}':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6,tile=${cols}x${rows}:padding=3" -frames:v 1 "$out"
echo "$out ($n Bilder)"
