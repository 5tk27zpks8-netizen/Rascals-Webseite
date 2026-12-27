#!/bin/bash
# Cap mit gebogenem Schirm (Folie 39): Geometrie -> Texturen -> Blender-Bau + Renders
set -e; cd "$(dirname "$0")"; export GARMENT_WORK=$PWD
python3 -I cap_geo.py
python3 -I cap_tex.py /home/user/Rascals-Webseite/teamshop-3d/assets-src/motive/${CAP_MOTIV:-helm-logo-farbig}.png | tail -1
[ "$CAP_VERSCHLUSS" = schnalle ] && python3 -I cap_schnalle_tex.py
CAP_EXPOSURE=-0.9 CAP_ORTHO=0.39 CAP_KAT_AZ=${KAZ:-40} CAP_LOGO_W=${CAP_LOGO_W:-0.108} CAP_LOGO_Z0=${CAP_LOGO_Z0:-0.019} CAP_SAMPLES=${CAP_SAMPLES:-128} /opt/tools/bpyenv/bin/python cap_build.py 2>&1 | grep -E "Patch|ok$|rror|line"
