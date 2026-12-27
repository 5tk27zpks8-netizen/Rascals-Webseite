import base64,json,subprocess,sys
T='/home/user/Rascals-Webseite/teamshop-3d'; A=T+'/assets-src/trellis/'
subprocess.run([T+'/node_modules/.bin/esbuild','main.js','--bundle','--minify','--format=iife','--outfile=main.min.js'],check=True,env={'NODE_PATH':T+'/node_modules','PATH':'/usr/bin:/bin:/usr/local/bin:/opt/node22/bin'})
L=[('shirt','oversize-washed','Oversize-Shirt washed','Shirt',.49),('hoodie','hoodie-navy-college','Hoodie Navy','Hoodie',float(sys.argv[1])),('cap','cap-gebogen-helm','Cap mit Helmlogo','Cap',float(sys.argv[2]))]
M={k:dict(titel=t,kurz=s,exp=e,glb=base64.b64encode(open(A+f+'.web.glb','rb').read()).decode()) for k,f,t,s,e in L}
html='''<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rascals 3D-Modelle zum Drehen</title><style>
html,body{margin:0;height:100%;overflow:hidden;background:#e9eaec;color:#14181f;font:500 16px/1.3 system-ui,sans-serif}#c{position:fixed;inset:0;width:100%;height:100%;touch-action:none;cursor:grab}#c:active{cursor:grabbing}
h1{position:fixed;left:20px;top:16px;margin:0;font-size:20px;font-weight:650;pointer-events:none}footer{position:fixed;left:0;right:0;bottom:0;padding:12px 16px calc(12px + env(safe-area-inset-bottom));display:flex;gap:8px;justify-content:center;flex-wrap:wrap}nav{display:flex;gap:8px}
button{min-height:44px;padding:0 16px;border:1px solid #b9bdc4;border-radius:8px;background:#fff;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#0b1f3f;border-color:#0b1f3f;color:#fff}button:focus-visible{outline:3px solid #d8142a;outline-offset:2px}</style></head><body><canvas id="c" aria-label="Drehbares 3D-Modell"></canvas><h1 id="t"></h1><footer><nav aria-label="Produkt"></nav><button id="a" aria-pressed="false">Automatisch drehen</button></footer>
<script>window.MODELLE=@@M@@</script><script>@@J@@</script></body></html>'''.replace('@@M@@',json.dumps(M)).replace('@@J@@',open('main.min.js').read().replace('</script','<\\/script'))
open('rascals-3d-ansicht.html','w').write(html); print(len(html)/1e6,'MB')
