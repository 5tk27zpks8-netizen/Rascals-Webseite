#!/usr/bin/env python3
"""Bewegungsenergie je Bild im Bildschirmbereich und erkannte Bewegungsabschnitte.

Aufruf: motion.py VIDEO OUT.csv [--fps 60] [--thresh 2.0]
"""
import argparse, csv, signal, subprocess, sys
signal.signal(signal.SIGPIPE, signal.SIG_DFL)
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--fps", type=float, default=60)
ap.add_argument("--thresh", type=float, default=2.0)
a = ap.parse_args()
crop = subprocess.check_output([__file__.rsplit("/", 1)[0] + "/crop.sh", a.video], text=True).strip()
W, H = 160, 164
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", a.video, "-vf", f"fps={a.fps},{crop},scale={W}:{H},format=gray", "-f", "rawvideo", "-"]
raw = subprocess.run(cmd, capture_output=True, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
diff = np.concatenate([[0.0], np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))])
t = np.arange(len(diff)) / a.fps
with open(a.out, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["t", "energie"])
    for ti, d in zip(t, diff): w.writerow([f"{ti:.3f}", f"{d:.3f}"])
# Abschnitte: Energie über Schwelle, Lücken < 0,1 s zusammenfassen
on = diff > a.thresh
segs, start = [], None
for i, v in enumerate(on):
    if v and start is None: start = i
    if not v and start is not None:
        segs.append([start, i - 1]); start = None
if start is not None: segs.append([start, len(on) - 1])
merged = []
for s in segs:
    if merged and (s[0] - merged[-1][1]) / a.fps < 0.1: merged[-1][1] = s[1]
    else: merged.append(s)
print(f"{len(frames)} Bilder, {len(frames)/a.fps:.2f} s, Schwelle {a.thresh}")
print("start   ende    dauer  spitze  spitze_bei(rel)")
for s, e in merged:
    seg = diff[s:e + 1]; pk = int(seg.argmax())
    print(f"{t[s]:6.2f}  {t[e]:6.2f}  {t[e]-t[s]:5.2f}  {seg.max():6.1f}  {pk/max(1,len(seg)-1):.2f}")
