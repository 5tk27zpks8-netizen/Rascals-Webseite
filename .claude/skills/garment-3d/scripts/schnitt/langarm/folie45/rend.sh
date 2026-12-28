#!/bin/bash
# Winkel rendern, je zwei gleichzeitig
B=/opt/tools/bpyenv/bin/python; cat > _r.py <<'P'
import bpy,sys,math,os
bpy.ops.wm.open_mainfile(filepath='scene.blend'); sc=bpy.context.scene; sc.render.threads_mode='FIXED'; sc.render.threads=2
for i in sys.argv[-1].split(','): bpy.data.objects['piv'].rotation_euler=(0,0,math.radians(45*float(i))); sc.render.filepath=os.getcwd()+'/'+os.environ.get('PRE','ang')+i+'.png'; bpy.ops.render.render(write_still=True)
P
echo ${ANGS:-0 1 2 3 4 5 6 7} | tr ' ' '\n' | xargs -P 2 -I{} sh -c "$B _r.py -- {} >/dev/null 2>&1"
