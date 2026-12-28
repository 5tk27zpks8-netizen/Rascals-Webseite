import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';
const M=window.MODELLE, c=document.getElementById('c');
const r=new THREE.WebGLRenderer({canvas:c,antialias:!location.hash.includes('noaa'),alpha:true,preserveDrawingBuffer:true}); r.setPixelRatio(Math.min(devicePixelRatio,location.hash.includes('ss')?4:2)); r.toneMapping=THREE.LinearToneMapping; r.shadowMap.enabled=true; r.shadowMap.type=THREE.PCFShadowMap;
const s=new THREE.Scene(), cam=new THREE.PerspectiveCamera(24,1,.1,20), ctl=new OrbitControls(cam,c); ctl.enableDamping=true; ctl.enablePan=false; ctl.minPolarAngle=.6; ctl.maxPolarAngle=2.1; ctl.autoRotateSpeed=1.6;
const rig=new THREE.Group(); s.add(rig);
// Licht wie im Prüfrenderer, folgt der Kamera
const E=(x,y,z)=>new THREE.Euler(x*Math.PI/180,y*Math.PI/180,z*Math.PI/180);
for(const [e,i,sh] of [[E(50,0,-35),3,1],[E(60,0,145),2.2,0],[E(35,0,-10),3.4,1]]){const d=new THREE.DirectionalLight(0xffffff,i); const v=new THREE.Vector3(0,0,1).applyEuler(new THREE.Euler(e.x,e.y,e.z,'ZYX')); d.position.set(v.x,v.z,-v.y).multiplyScalar(3); if(sh){d.castShadow=true; d.shadow.mapSize.set(2048,2048); Object.assign(d.shadow.camera,{left:-.7,right:.7,top:.7,bottom:-.7,near:.5,far:6}); d.shadow.radius=9; d.shadow.blurSamples=16; d.shadow.bias=-.0006; d.shadow.normalBias=.006;} rig.add(d,d.target);}
const fuell=new THREE.DirectionalLight(0xffffff,0); fuell.position.set(2.7,.7,.75); rig.add(fuell,fuell.target); // Aufhellung der Schattenseite
const hemi=new THREE.HemisphereLight(0xe8e8ee,0x9a9aa2,2.7); s.add(hemi);
const env=new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(),.04).texture;
const L=new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder); let akt=null, aktK=null, cache={};
const bin=b=>Uint8Array.from(atob(b),x=>x.charCodeAt(0)).buffer;
async function zeig(k){const m=M[k]; document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===k)); if(!cache[k]){const g=await L.parseAsync(bin(m.glb),''); const o=g.scene; o.traverse(q=>{if(q.isMesh){q.castShadow=!q.material.transparent; q.receiveShadow=true; for(const t of [q.material.map,q.material.normalMap]) if(t){t.anisotropy=8;} if(q.material.metalness>.5){q.material.envMap=env; q.material.envMapIntensity=.8;} if(q.material.name.startsWith('Innen')){q.material.polygonOffset=true; q.material.polygonOffsetFactor=1; q.material.polygonOffsetUnits=20;} if(q.material.transparent){q.material.depthWrite=false; q.material.polygonOffset=true; q.material.polygonOffsetFactor=-2; q.renderOrder=2;}}}); const b=new THREE.Box3().setFromObject(o), z=b.getCenter(new THREE.Vector3()), h=b.getSize(new THREE.Vector3()); o.position.sub(z); const p=new THREE.Group(); p.add(o); p.userData.h=h; cache[k]=p;}
 if(akt) s.remove(akt); akt=cache[k]; aktK=k; s.add(akt); r.toneMappingExposure=m.exp; rig.traverse(q=>{if(q.castShadow&&q.shadow) q.shadow.intensity=m.sch??1; if(q.isDirectionalLight&&q!==fuell){q.userData.i??=q.intensity; q.intensity=q.userData.i*(m.dir??1);}}); document.getElementById('t').textContent=m.titel; fuell.intensity=m.fuell??0; hemi.intensity=m.hemi??2.7; hemi.groundColor.set(m.boden??0x9a9aa2); hemi.color.set(m.himmel??0xe8e8ee); document.documentElement.style.background=document.body.style.background=m.bg||''; document.getElementById('t').style.color=m.bg?'#fff':''; passt(1);}
function passt(reset){const w=innerWidth,h=innerHeight-document.querySelector('footer').offsetHeight; c.style.height=h+'px'; r.setSize(w,h,false); cam.aspect=w/h; if(akt){const u=akt.userData.h, br=Math.hypot(u.x,u.z*.4), d=Math.max(u.y*1.28,br*1.12/cam.aspect)/2/Math.tan(cam.fov*Math.PI/360)+u.z/2; ctl.minDistance=d*.35; ctl.maxDistance=d*1.5; if(reset){cam.position.set(0,d*(M[aktK].elev||.09),d);}} cam.updateProjectionMatrix();}
addEventListener('resize',()=>passt(1));
for(const k in M){const b=document.createElement('button'); b.textContent=M[k].kurz; b.dataset.k=k; b.onclick=()=>zeig(k); document.querySelector('nav').append(b);}
const a=document.getElementById('a'); a.onclick=()=>{ctl.autoRotate=!ctl.autoRotate; a.setAttribute('aria-pressed',ctl.autoRotate); a.textContent=ctl.autoRotate?'Drehung anhalten':'Automatisch drehen';};
window.V={zeig,szene:s,cam,ctl,winkel:i=>{const d=cam.position.length(),t=i*Math.PI/4; ctl.autoRotate=false; cam.position.set(Math.sin(t)*d,d*(M[aktK].elev||.09),Math.cos(t)*d);},info:r.info};
let n=0,t0=performance.now(); window.FPS=0; r.setAnimationLoop(()=>{ctl.update(); rig.rotation.y=Math.atan2(cam.position.x,cam.position.z); r.render(s,cam); if(++n%30===0){const t=performance.now(); window.FPS=30000/(t-t0); t0=t;}});
zeig(Object.keys(M)[0]).then(()=>window.FERTIG=1);
