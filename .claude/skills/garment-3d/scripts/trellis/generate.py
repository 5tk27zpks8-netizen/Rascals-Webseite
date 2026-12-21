import shutil, time
from gradio_client import Client, handle_file
import os; W=os.environ.get('GARMENT_WORK','./work').rstrip('/')
c=Client('trellis-community/TRELLIS', headers={'x-hf-authorization': 'Bearer proxy-injected'}, verbose=False)
c.predict(api_name='/start_session')
t=time.time()
r=c.predict(handle_file(W+'/pre.png'), [], 1, 7.5, 25, 3.0, 25, 'stochastic', 0.95, 2048, api_name='/generate_and_extract_glb')
print('gen s', round(time.time()-t,1))
vid, glb, _ = r
shutil.copy(vid['video'] if isinstance(vid,dict) else vid, W+'/sweater.mp4'); shutil.copy(glb, W+'/sweater_orig.glb'); print('ok')
