#!/usr/bin/env bash
# Gibt den ffmpeg-crop-Ausdruck für den Laptop-Bildschirm aus (skaliert auf die Videobreite).
set -euo pipefail
w=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$1")
s=$(python3 -c "print($w/1180)")
python3 - "$s" <<'PY'
import sys
s=float(sys.argv[1])
print(f"crop={int(1060*s)//2*2}:{int(1080*s)//2*2}:{int(60*s)//2*2}:{int(700*s)//2*2}")
PY
