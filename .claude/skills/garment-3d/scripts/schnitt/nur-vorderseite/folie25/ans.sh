. ./env.sh; bash schnell.sh $1 2>&1 | tail -4; grep -a "Error\|line" tex.log form.log; python3 -I ton.py $1; python3 tt.py $1 2>/dev/null;  python3 -I - $1 <<'P' 2>/dev/null
import cv2,numpy as np,sys
I=lambda i:cv2.imread(sys.argv[1]+'/browser-gross-%d.png'%i)
c=[I(1)[180:1480,380:1330],I(2)[180:1480,520:1130],I(6)[180:1480,520:1130],I(4)[180:1480,120:1560]]
o=np.hstack(c).astype(float); cv2.imwrite('t2.png',np.clip((o-110)*1.75,0,255))
P
