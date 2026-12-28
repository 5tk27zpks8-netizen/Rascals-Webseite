# Erstlauf: Rückenumriss = gespiegelte Vorderseite, Form, Rückseite, Form
. ./env.sh; python3 -I -c "
import cv2,numpy as np; i=cv2.imread('front_rgba.png',-1); c=2*(1127.0/2*.635+177.9); cv2.imwrite('back_rgba.png',cv2.warpAffine(i,np.float32([[-1,0,c],[0,1,0]]),(i.shape[1],i.shape[0])))"
python3 -I -c "import cv2; cv2.imwrite('back.png',cv2.flip(cv2.imread('front.png'),1))"
python3 form.py > form.log && python3 rueckfoto.py
