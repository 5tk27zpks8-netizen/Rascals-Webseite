#!/usr/bin/env bash
# Kennwerte eines Videos: Breite, Höhe, fps, Bildzahl, Dauer.
set -euo pipefail
f="$1"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames:format=duration -of default=nw=1 "$f"
