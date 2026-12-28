set -e; . ./env.sh; [ "$FROM" = tex ] || python3 form.py > form.log; PYTHONDONTWRITEBYTECODE=1 python3 textur.py
/opt/tools/bpyenv/bin/python bau.py 2>&1 | grep -E "Error|error|Dreiecke|line " ; bash rend.sh
