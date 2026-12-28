#!/usr/bin/env bash
# Übersicht eines Videos als Kontaktbögen (Standard 2 fps, 5x4 Kacheln, Zeitstempel je Kachel).
set -euo pipefail
v="$1"; out="$2"; fps="${3:-2}"
mkdir -p "$out"
crop=$("$(dirname "$0")/crop.sh" "$v")
ffmpeg -nostdin -v error -y -i "$v" -vf "fps=$fps,$crop,scale=300:-2,drawtext=text='%{pts\:hms}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6,tile=5x4:padding=4" "$out/overview_%02d.jpg"
ls "$out"/overview_*.jpg
