#!/bin/bash
# FROM=form|tex, ANGS
set -e; [ "$FROM" = tex ] || python3 form.py > form.log; python3 polo.py > polo.log; python3 -c "import sys" ; PYTHONDONTWRITEBYTECODE=1 python3 textur.py
/opt/tools/bpyenv/bin/python bau.py 2>&1 | grep -E "Error|error|Dreiecke|line " ; bash rend.sh
