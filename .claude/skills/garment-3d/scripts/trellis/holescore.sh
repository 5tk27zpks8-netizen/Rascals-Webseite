#!/bin/bash
# Bewertet sweater_orig.glb: dunkle Pixel (Löcher/Höhlen) in grauen Vorder- und Rückansichten
B=/opt/tools/bpyenv/bin/python
OV_DENT_IT=0 GARMENT_WORK=$PWD $B smooth.py >/dev/null 2>&1
$B greyfront.py >/dev/null 2>&1; cp sweater_grey.png g_f.png; $B greytest.py >/dev/null 2>&1; cp sweater_grey.png g_b.png
python3 -I -c "
import numpy as np; from PIL import Image
t=0
for f in ('g_f.png','g_b.png'):
    a=np.array(Image.open(f).convert('RGB')).astype(int); L=a.mean(-1); t+=int((L<45).sum())
print(t)"
