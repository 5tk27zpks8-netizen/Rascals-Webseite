/*
  RASCALS CLOTH — lebendige Kleidung an Stange und Wand.

  Quelle fuer assets/rascals-cloth.js (gebaut mit esbuild, siehe README.md).
  WebGL ueber OGL (github.com/oframe/ogl, Unlicense).

  WAS PASSIERT
  - Jedes Teil wird ein Stoffnetz statt einer flachen Platte: leicht gewoelbt
    (Volumen), von links oben beleuchtet, mit weichem Schatten auf der Wand.
  - Jedes Teil ist ein Pendel am Buegel. Bewegt sich die Stange (Wischen,
    Scrollen, Seitenwechsel), neigt es sich gegen die Bewegung, schwingt
    nach und kommt zur Ruhe. Der Saum haengt dem Buegel hinterher, der Stoff
    wirft kleine Wellen. Wer mit der Maus durchstreift, stoesst Teile an.
  - Der weisse Fotohintergrund wird einmal pro Bild per Flutfuellung vom
    Rand her entfernt. Weisse Drucke auf dem Stoff bleiben stehen, kleine
    Markenlogos in den Bildecken verschwinden.

  WAS BLEIBT
  - Layout, Klicks, Tastatur, Screenreader: alles weiter im DOM. Die Engine
    liest nur Positionen und Zustaende (:hover, :focus-visible, .is-picked,
    Deckkraft) und zeichnet darueber.
  - Ohne WebGL, ohne CORS-Freigabe fuer ein Bild oder bei "Bewegung
    reduzieren" bleibt die bisherige CSS-Fassung stehen.

  MARKUP
    [data-cloth-root]        Abschnitt; --turn wird hier gelesen
      [data-cloth-stage]     Flaeche, die die Leinwand ueberdeckt
        [data-cloth-list]    Liste der Teile (wird beim Wischen beschnitten)
          li > [data-cloth="garment"|"cap"]  das bewegte Element (Drehpunkt oben Mitte)
                 img                          das Produktfoto
*/
import { Renderer } from 'ogl/src/core/Renderer.js';
import { Program } from 'ogl/src/core/Program.js';
import { Mesh } from 'ogl/src/core/Mesh.js';
import { Geometry } from 'ogl/src/core/Geometry.js';
import { Texture } from 'ogl/src/core/Texture.js';

const DEG = Math.PI / 180;

const VERT = /* glsl */ `
precision highp float;
attribute vec2 uv;
uniform vec2 uCanvas;
uniform vec2 uPivot;
uniform vec4 uImg;
uniform float uTurn, uLift, uLiftY, uScale, uSwing, uTilt;
uniform float uBendX, uBendZ, uRipple, uTime, uDepth, uPersp, uFlex, uShadow, uZ0;
uniform vec2 uShadowOff;
varying vec2 vUv;
varying vec3 vNormal;

vec3 deform(vec2 st) {
  float x = uImg.x + st.x * uImg.z;
  float y = uImg.y + st.y * uImg.w;
  float u = st.x - 0.5;
  float hang = smoothstep(0.06, 1.0, st.y);
  float lag = pow(hang, 1.6) * uFlex;
  // Volumen: in der Mitte nach vorn gewoelbt, an den Seiten flach.
  float bulge = uDepth * uImg.z * pow(max(cos(u * 3.14159), 0.0), 0.75) * smoothstep(0.0, 0.32, st.y);
  // uZ0: Wölbung an den Buegelspitzen = Ebene des Buegels.
  float z = bulge - uZ0;
  x += lag * uBendX * uImg.w;
  z += lag * uBendZ * uImg.w;
  // Stoffwellen, die nach unten laufen.
  z += uRipple * uImg.z * sin(st.y * 9.0 - uTime * 6.0 + u * 2.6) * lag;
  x += uRipple * 0.35 * uImg.z * sin(st.y * 6.0 - uTime * 4.6) * lag;
  return vec3(x, y, z);
}

vec3 turn3(vec3 p) {
  float cy = cos(uTurn), sy = sin(uTurn);
  p = vec3(p.x * cy + p.z * sy, p.y, -p.x * sy + p.z * cy);
  float cx = cos(uTilt), sx = sin(uTilt);
  p = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
  float cz = cos(uSwing), sz = sin(uSwing);
  return vec3(p.x * cz - p.y * sz, p.x * sz + p.y * cz, p.z);
}

void main() {
  vec2 st = uv;
  vec3 p = deform(st);
  vec3 dx = deform(st + vec2(0.01, 0.0)) - p;
  vec3 dy = deform(st + vec2(0.0, 0.01)) - p;
  vNormal = turn3(normalize(cross(dx, dy)));
  vUv = st;

  // Gleiche Reihenfolge wie im CSS: perspective translateY rotateZ rotateX rotateY translateZ scale
  vec3 q = p * uScale;
  q.z += uLift;
  q = turn3(q);
  q.y += uLiftY;

  if (uShadow > 0.5) {
    // Schatten auf der Wand: je weiter vorn, desto weiter versetzt.
    q.xy += uShadowOff * (1.0 + max(q.z, 0.0) / 45.0);
    q.z = 0.0;
  }
  float w = 1.0 - q.z / uPersp;
  vec2 screen = uPivot + q.xy / w;
  vec2 ndc = vec2(screen.x / uCanvas.x * 2.0 - 1.0, 1.0 - screen.y / uCanvas.y * 2.0);
  gl_Position = vec4(ndc * w, 0.0, w);
}
`;

const FRAG = /* glsl */ `
precision highp float;
uniform sampler2D tMap;
uniform float uAlpha, uShadow;
uniform vec2 uTexel;
varying vec2 vUv;
varying vec3 vNormal;

void main() {
  if (uShadow > 0.5) {
    float a = 0.0;
    for (int i = -2; i <= 2; i++) {
      for (int j = -2; j <= 2; j++) {
        a += texture2D(tMap, vUv + vec2(float(i), float(j)) * uTexel * 5.0).a;
      }
    }
    a = a / 25.0 * 0.2 * uAlpha;
    gl_FragColor = vec4(vec3(0.13, 0.145, 0.29) * a, a);
    return;
  }
  vec4 tex = texture2D(tMap, vUv); // vormultipliziert
  vec3 n = normalize(vNormal);
  if (!gl_FrontFacing) n = -n;
  vec3 L = normalize(vec3(-0.35, -0.55, 0.76));
  float diff = max(dot(n, L), 0.0);
  float shade = 0.6 + 0.5 * diff;
  float spec = pow(max(dot(n, normalize(L + vec3(0.0, 0.0, 1.0))), 0.0), 28.0) * 0.07;
  vec3 col = tex.rgb * shade + spec * tex.a;
  gl_FragColor = vec4(col, tex.a) * uAlpha;
}
`;

/* ---------------------------------------------------------------------
   Bild vorbereiten: weissen Hintergrund vom Rand her entfernen.
   --------------------------------------------------------------------- */
const textureCache = new Map();
function loadMasked(url, maxSide, single) {
  const key = `${url}|${maxSide}|${single ? 1 : 0}`;
  if (textureCache.has(key)) return textureCache.get(key);
  const job = new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.decoding = 'async';
    img.onload = () => {
      try { resolve(maskWhite(img, maxSide, single)); } catch (error) { reject(error); }
    };
    img.onerror = () => reject(new Error('image'));
    img.src = url;
  });
  textureCache.set(key, job);
  return job;
}

function maskWhite(img, maxSide, single) {
  const ratio = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight));
  const w = Math.max(8, Math.round(img.naturalWidth * ratio));
  const h = Math.max(8, Math.round(img.naturalHeight * ratio));
  const canvas = document.createElement('canvas');
  canvas.width = w; canvas.height = h;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(img, 0, 0, w, h);
  const image = ctx.getImageData(0, 0, w, h); // wirft ohne CORS
  const d = image.data;
  const n = w * h;
  const minOf = (i) => Math.min(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]);
  const maxOf = (i) => Math.max(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]);
  const whiteish = (i) => d[i * 4 + 3] < 30 || (minOf(i) >= 228 && maxOf(i) - minOf(i) < 22);

  // 1. Hintergrund: weiss und mit dem Rand verbunden.
  const bg = new Uint8Array(n);
  const stack = new Int32Array(n);
  let top = 0;
  const seed = (i) => { if (!bg[i] && whiteish(i)) { bg[i] = 1; stack[top++] = i; } };
  for (let x = 0; x < w; x += 1) { seed(x); seed((h - 1) * w + x); }
  for (let y = 0; y < h; y += 1) { seed(y * w); seed(y * w + w - 1); }
  while (top) {
    const i = stack[--top];
    const x = i % w;
    if (x > 0) seed(i - 1);
    if (x < w - 1) seed(i + 1);
    if (i >= w) seed(i - w);
    if (i < n - w) seed(i + w);
  }
  let bgCount = 0;
  for (let i = 0; i < n; i += 1) bgCount += bg[i];
  if (bgCount < n * 0.12) throw new Error('kein heller Hintergrund');

  // 2. Nur die grossen Flaechen behalten (Ware), kleine Inseln (Logos in den Ecken) raus.
  const label = new Int32Array(n);
  const sizes = [0];
  const boxes = [null];
  for (let i = 0; i < n; i += 1) {
    if (bg[i] || label[i]) continue;
    const id = sizes.length;
    let size = 0;
    const box = [w, h, 0, 0];
    top = 0; stack[top++] = i; label[i] = id;
    while (top) {
      const j = stack[--top];
      size += 1;
      const x = j % w, y = (j - x) / w;
      if (x < box[0]) box[0] = x;
      if (y < box[1]) box[1] = y;
      if (x > box[2]) box[2] = x;
      if (y > box[3]) box[3] = y;
      const near = [x > 0 ? j - 1 : -1, x < w - 1 ? j + 1 : -1, j >= w ? j - w : -1, j < n - w ? j + w : -1];
      for (const k of near) if (k >= 0 && !bg[k] && !label[k]) { label[k] = id; stack[top++] = k; }
    }
    sizes.push(size);
    boxes.push(box);
  }
  const biggest = Math.max(...sizes);
  let keep = sizes.map((s) => s >= biggest * 0.12);

  // Fotos mit Vorder- und Rueckansicht untereinander: nur das Teil, das oben
  // in der Mitte beginnt, kommt auf den Buegel.
  if (single) {
    let main = 0;
    for (let y = 0; y < h && !main; y += 1) {
      for (let x = Math.round(w * 0.3); x < w * 0.7; x += 1) {
        const id = label[y * w + x];
        if (id && sizes[id] >= biggest * 0.25) { main = id; break; }
      }
    }
    if (!main) main = sizes.indexOf(biggest);
    const m = boxes[main];
    // Ausdehnung des Hauptteils je Zeile: Kleinteile (Reissverschluss,
    // Kordel) bleiben nur, wenn sie innerhalb dieser Silhouette liegen –
    // Herstellerlogos neben der Kapuze fliegen raus.
    const rowL = new Int32Array(h).fill(w), rowR = new Int32Array(h).fill(-1);
    for (let i = 0; i < n; i += 1) {
      if (label[i] !== main) continue;
      const x = i % w, y = (i - x) / w;
      if (x < rowL[y]) rowL[y] = x;
      if (x > rowR[y]) rowR[y] = x;
    }
    keep = sizes.map((size, id) => {
      if (!id || size < biggest * 0.002) return false;
      if (id === main) return true;
      const b = boxes[id];
      const cx = (b[0] + b[2]) / 2, cy = Math.round((b[1] + b[3]) / 2);
      const inside = cy >= m[1] && cy <= m[3] && cx > rowL[cy] && cx < rowR[cy];
      const overlap = Math.min(b[3], m[3]) - Math.max(b[1], m[1]);
      return inside || (size >= biggest * 0.12 && overlap > (b[3] - b[1]) * 0.6);
    });
  }

  // 3. Alpha setzen, Kanten weich, Weiss aus den Kantenpixeln herausrechnen.
  for (let i = 0; i < n; i += 1) {
    const o = i * 4;
    if (bg[i] || !keep[label[i]]) { d[o + 3] = 0; continue; }
    const x = i % w;
    const edge = (x > 0 && bg[i - 1]) || (x < w - 1 && bg[i + 1]) || (i >= w && bg[i - w]) || (i < n - w && bg[i + w]);
    if (!edge) continue;
    const a = Math.min(1, Math.max(0.25, (255 - minOf(i)) / 70));
    for (let c = 0; c < 3; c += 1) d[o + c] = Math.max(0, Math.min(255, (d[o + c] - 255 * (1 - a)) / a));
    d[o + 3] = Math.round(a * 255);
  }
  ctx.putImageData(image, 0, 0);

  // Wurde eine zweite Ansicht darunter entfernt: Bild unten abschneiden, damit
  // das verbleibende Teil die volle Breite bekommt.
  let out = canvas;
  if (single) {
    let bottom = 0;
    keep.forEach((k, id) => { if (k && boxes[id][3] > bottom) bottom = boxes[id][3]; });
    const cut = Math.min(h, bottom + Math.round(h * 0.02) + 1);
    if (cut < h * 0.85) {
      out = document.createElement('canvas');
      out.width = w; out.height = cut;
      out.getContext('2d').drawImage(canvas, 0, 0);
    }
  }
  const H = out.height;

  // Silhouette je Zeile (links/rechts), damit der Buegel in die Schultern passt.
  const left = new Int16Array(H).fill(-1);
  const right = new Int16Array(H).fill(-1);
  for (let y = 0; y < H; y += 1) {
    for (let x = 0; x < w; x += 1) if (d[(y * w + x) * 4 + 3] > 140) { left[y] = x; break; }
    if (left[y] < 0) continue;
    for (let x = w - 1; x >= 0; x -= 1) if (d[(y * w + x) * 4 + 3] > 140) { right[y] = x; break; }
  }
  out.profile = { w, h: H, left, right };
  return out;
}

/* ---------------------------------------------------------------------
   Physik
   --------------------------------------------------------------------- */
const KIND = {
  garment: { persp: 1100, k: 26, c: 1.25, couple: 0.32, drag: 0.00013, flex: 1, depth: 0.085, maxSwing: 0.42, hoverLift: 60, pickLift: 80, liftY: [0, 0], scale: [1, 1], baseZ: 0, baseTurn: null },
  cap: { persp: 900, k: 60, c: 2.6, couple: 0.18, drag: 0.00007, flex: 0.18, depth: 0.13, maxSwing: 0.22, hoverLift: 0, pickLift: 0, liftY: [-6, -10], scale: [1.04, 1.1], baseZ: -2 * DEG, baseTurn: -16 * DEG }
};

const spring = (s, target, k, c, dt) => {
  s.v += (-k * (s.x - target) - c * s.v) * dt;
  s.x += s.v * dt;
};
const ease = (rate, dt) => 1 - Math.exp(-rate * dt);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const canHover = () => window.matchMedia('(hover: hover)').matches;

class ClothStage {
  constructor(root) {
    this.root = root;
    this.stage = root.querySelector('[data-cloth-stage]') || root;
    this.items = [];
    this.time = 0;
    this.visible = false;
    this.pointer = null;

    const canvas = document.createElement('canvas');
    canvas.className = 'cloth-canvas';
    canvas.setAttribute('aria-hidden', 'true');
    const lists = [...this.stage.querySelectorAll(':scope > [data-cloth-list]')];
    if (lists.length) lists[lists.length - 1].after(canvas); else this.stage.append(canvas);
    this.canvas = canvas;

    this.renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: true, premultipliedAlpha: true, antialias: true, depth: false });
    const gl = this.gl = this.renderer.gl;
    gl.clearColor(0, 0, 0, 0);
    this.isGL2 = this.renderer.isWebgl2;

    const cols = 18, rows = 26;
    const uv = [], index = [];
    for (let y = 0; y <= rows; y += 1) for (let x = 0; x <= cols; x += 1) uv.push(x / cols, y / rows);
    for (let y = 0; y < rows; y += 1) for (let x = 0; x < cols; x += 1) {
      const a = y * (cols + 1) + x, b = a + 1, c = a + cols + 1, d = c + 1;
      index.push(a, c, b, b, c, d);
    }
    this.geometry = new Geometry(gl, {
      uv: { size: 2, data: new Float32Array(uv) },
      index: { data: new Uint16Array(index) }
    });
    const u = (value) => ({ value });
    this.program = new Program(gl, {
      vertex: VERT,
      fragment: FRAG,
      transparent: true,
      cullFace: null,
      depthTest: false,
      depthWrite: false,
      uniforms: {
        tMap: u(null), uCanvas: u([1, 1]), uPivot: u([0, 0]), uImg: u([0, 0, 1, 1]),
        uTurn: u(0), uLift: u(0), uLiftY: u(0), uScale: u(1), uSwing: u(0), uTilt: u(0),
        uBendX: u(0), uBendZ: u(0), uRipple: u(0), uTime: u(0), uDepth: u(0.08), uZ0: u(0), uPersp: u(1100),
        uFlex: u(1), uShadow: u(0), uShadowOff: u([7, 12]), uAlpha: u(1), uTexel: u([0.002, 0.002])
      }
    });
    this.mesh = new Mesh(gl, { geometry: this.geometry, program: this.program });

    this.scan();
    this.observe();
  }

  scan() {
    this.root.querySelectorAll('[data-cloth]').forEach((el) => {
      if (el.dataset.clothBound) return;
      el.dataset.clothBound = '1';
      const img = el.querySelector('img');
      const box = el.closest('li') || el.parentElement;
      if (!img || !box) return;
      const kind = KIND[el.dataset.cloth] || KIND.garment;
      const item = {
        el, img, box, kind,
        hanger: el.querySelector('[data-cloth-hanger]'),
        list: el.closest('[data-cloth-list]'),
        texture: null, ready: false,
        swing: { x: 0, v: 0 }, tilt: { x: 0, v: 0 },
        turn: { x: 0, v: 0 }, lift: { x: 0, v: 0 }, liftY: { x: 0, v: 0 }, scale: { x: 1, v: 0 },
        last: null, vel: [0, 0], acc: [0, 0], picked: false, alpha: 1,
        seed: Math.random() * 100,
        // Schaukelrichtung beim Hopsen: abwechselnd, etwas unterschiedlich stark.
        sway: (this.items.length % 2 ? 1 : -1) * (0.6 + Math.random() * 0.4)
      };
      this.items.push(item);
      const go = () => this.prepare(item);
      if (img.complete && img.naturalWidth) go(); else img.addEventListener('load', go, { once: true });
    });
  }

  async prepare(item) {
    const url = item.img.dataset.clothSrc || item.img.currentSrc || item.img.src;
    const display = Math.max(item.img.clientWidth, item.img.clientHeight, 160) * Math.min(window.devicePixelRatio || 1, 2);
    const maxSide = clamp(Math.round(display * 1.35), 512, 1280);
    try {
      const canvas = await loadMasked(url, maxSide, item.kind === KIND.garment);
      item.profile = canvas.profile;
      item.natural = [canvas.width, canvas.height];
      // Freigestelltes Bild auch fuer die Detailansicht der Startseite.
      item.el.__clothSize = [canvas.width, canvas.height];
      canvas.toBlob((blob) => { if (blob) item.el.__clothUrl = URL.createObjectURL(blob); }, 'image/png');
      const gl = this.gl;
      item.texture = new Texture(gl, {
        image: canvas,
        flipY: false,
        premultiplyAlpha: true,
        generateMipmaps: this.isGL2,
        minFilter: this.isGL2 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR,
        magFilter: gl.LINEAR,
        wrapS: gl.CLAMP_TO_EDGE,
        wrapT: gl.CLAMP_TO_EDGE
      });
      item.texel = [1 / canvas.width, 1 / canvas.height];
      // Startzustand wie im CSS, damit nichts springt.
      item.turn.x = this.targetTurn(item);
      item.ready = true;
      item.el.classList.add('is-cloth');
      // Etiketten liegen sonst unter der Leinwand: auf eine eigene Ebene
      // ueber dem Stoff heben, die dieselbe Bewegung bekommt.
      const tags = [...item.el.querySelectorAll('[data-cloth-tag]')];
      const svg = item.hanger?.querySelector('svg');
      if (tags.length || svg) {
        const follow = document.createElement('span');
        follow.className = `cloth-follow cloth-follow--${item.el.dataset.cloth}`;
        follow.setAttribute('aria-hidden', 'true');
        // Der Haken kommt vorn aus dem Kragen: Er liegt ueber dem Stoff, die
        // Buegelarme bleiben darunter (im Stoff verborgen).
        if (svg) {
          const hook = document.createElement('span');
          hook.className = 'cloth-hook';
          const copy = svg.cloneNode(true);
          copy.querySelectorAll('path').forEach((path, i) => { if (i > 0) path.remove(); });
          hook.append(copy);
          hook.style.color = getComputedStyle(item.hanger).color;
          follow.append(hook);
          item.hook = hook;
        }
        tags.forEach((tag) => follow.append(tag));
        item.box.append(follow);
        item.follow = follow;
      }
      this.root.classList.add('is-cloth-live');
    } catch (error) {
      item.ready = false; // bleibt die CSS-Fassung
    }
  }

  baseTurn(item) {
    if (item.kind.baseTurn !== null) return item.kind.baseTurn;
    const raw = getComputedStyle(this.root).getPropertyValue('--turn').trim();
    const value = parseFloat(raw);
    if (Number.isNaN(value)) return 0;
    return raw.endsWith('rad') ? value : value * DEG;
  }

  offset(node, until) {
    let x = 0, y = 0;
    while (node && node !== until) { x += node.offsetLeft; y += node.offsetTop; node = node.offsetParent; }
    return [x, y];
  }

  // Buegel in die Schultern: Das Teil so weit anheben, dass die Spitzen der
  // Buegelarme knapp unter der ersten Zeile liegen, die breiter ist als der
  // Buegel. Dann verdeckt der Stoff die Arme, und nur der Haken schaut aus
  // dem Kragen.
  fitHanger(it, cx0, cy0, cw, ch) {
    const hang = it.hanger, pr = it.profile;
    if (!hang || !pr || !hang.offsetWidth) { it.z0 = 0; it.fitDx = 0; return 0; }
    const [hx0, hy0] = this.offset(hang, it.el);
    const hW = hang.offsetWidth, hH = hang.offsetHeight;
    const key = [cx0, cy0, cw, ch, hx0, hy0, hW, hH].map((v) => Math.round(v)).join('|');
    if (key === it.fitKey) return it.fitUp;
    const hx = hx0 + hW / 2;
    // Buegel (viewBox 120 x 52): Spitzen samt Strichkappe bei x 7 bis 113,
    // unterer Steg bei y 50. Etwas Luft, damit kein Ende heraussticht.
    const span = hW * (53 / 120) * 1.1;
    // Mitte des Teils (Schulterpartie) auf die Buegelmitte: Fotos sind nicht
    // immer mittig, am Buegel haengt das Teil aber gerade.
    let first = -1;
    for (let y = 0; y < pr.h && first < 0; y += 1) if (pr.left[y] >= 0) first = y;
    let mid = 0, cnt = 0;
    const y0 = first + Math.round(pr.h * 0.06), y1 = first + Math.round(pr.h * 0.2);
    for (let y = Math.max(0, y0); y < Math.min(pr.h, y1); y += 1) {
      if (pr.left[y] < 0) continue;
      mid += (pr.left[y] + pr.right[y] + 1) / 2; cnt += 1;
    }
    const dx = cnt ? clamp(hx - (cx0 + (mid / cnt / pr.w) * cw), -cw * 0.08, cw * 0.08) : 0;
    // Erste Zeile, die breiter ist als der Buegel (Massstab sc).
    const shoulderRow = (sc) => {
      for (let y = 0; y < pr.h; y += 1) {
        if (pr.left[y] < 0) continue;
        const l = cx0 + dx + (pr.left[y] / pr.w) * cw;
        const r = cx0 + dx + ((pr.right[y] + 1) / pr.w) * cw;
        if (l <= hx - span * sc && r >= hx + span * sc) return y;
      }
      return -1;
    };
    // Halbe Stoffbreite (um die Buegelmitte) in einer Hoehe y (Elementkoordinaten).
    const halfAt = (y) => {
      const row = clamp(Math.round(((y - cy0) / ch) * pr.h), 0, pr.h - 1);
      if (pr.left[row] < 0) return 0;
      const l = cx0 + dx + (pr.left[row] / pr.w) * cw;
      const r = cx0 + dx + ((pr.right[row] + 1) / pr.w) * cw;
      return Math.max(0, Math.min(hx - l, r - hx));
    };
    const topY = cy0 + (first / pr.h) * ch;
    const lift = (sc) => {
      const row = shoulderRow(sc);
      return row < 0 ? 0 : cy0 + (row / pr.h) * ch + ch * 0.03 - (hy0 + hH * sc * (51 / 52));
    };
    // Die Hakenschlaufe ueber der Stange bleibt frei: Das Teil darf hoechstens
    // bis knapp unter die Schlaufe reichen. Reicht die Hoehe dann nicht fuer
    // die Schultern (hohe Kapuze), wird dieser Buegel etwas schmaler.
    let scale = 1;
    let up = lift(1);
    for (let n = 0; n < 4; n += 1) {
      const maxUp = topY - (hy0 + hH * scale * 0.32);
      if (up <= maxUp) break;
      up = maxUp;
      const bar = hy0 + hH * scale * (51 / 52) - up + ch * 0.03;
      const need = clamp(halfAt(bar) / (span), 0.6, 1);
      if (Math.abs(need - scale) < 0.01) break;
      scale = need;
      up = Math.min(lift(scale), topY - (hy0 + hH * scale * 0.32));
    }
    up = clamp(up, -ch * 0.08, ch * 0.3);
    const tipsS = hy0 + hH * scale * (51 / 52);
    const spanS = span * scale;
    it.hanger.style.transform = scale < 0.995 ? `scale(${scale.toFixed(3)})` : '';
    it.el.style.setProperty('--hanger-scale', scale.toFixed(3));
    // Woelbung an den Buegelspitzen (gleiche Formel wie im Shader): Diese
    // Stelle soll in der Buegelebene liegen, sonst wandert der Stoff beim
    // seitlichen Drehen vom Buegel weg.
    const k = it.kind;
    const uTip = Math.min(0.5, spanS / cw);
    const t = clamp((tipsS + up - cy0) / ch / 0.32, 0, 1);
    it.z0 = k.depth * cw * Math.pow(Math.max(Math.cos(uTip * Math.PI), 0), 0.75) * t * t * (3 - 2 * t);
    it.fitKey = key;
    it.fitUp = up;
    it.fitDx = dx;
    // Sitz relativ zur Bildbreite, damit andere Groessen ihn uebernehmen koennen.
    it.el.__clothFit = { top: (cy0 - up - hy0) / cw, dx: dx / cw, hanger: hW / cw, scale };
    if (it.hook) Object.assign(it.hook.style, { left: `${hx0 + (hW * (1 - scale)) / 2}px`, top: `${hy0}px`, width: `${hW * scale}px` });
    it.el.style.setProperty('--cloth-dx', `${dx.toFixed(1)}px`);
    // Das (unsichtbare) Foto ruecken wir mit, damit Flug und Messungen passen.
    it.el.style.setProperty('--cloth-up', `${up.toFixed(1)}px`);
    return up;
  }

  state(item) {
    const el = item.el;
    const hover = canHover() && el.matches(':hover');
    const focus = el.matches(':focus-visible');
    const picked = el.classList.contains('is-picked');
    return { hover, focus, picked, front: hover || focus || picked };
  }

  targetTurn(item) {
    const s = this.state(item);
    return s.front ? 0 : this.baseTurn(item);
  }

  observe() {
    const io = new IntersectionObserver((entries) => {
      this.visible = entries.some((e) => e.isIntersecting);
      if (this.visible) this.start();
    }, { rootMargin: '120px' });
    io.observe(this.root);
    this.stage.addEventListener('pointermove', (event) => {
      const now = performance.now();
      if (this.pointer) {
        const dt = Math.max(8, now - this.pointer.t) / 1000;
        this.pointer.vx = (event.clientX - this.pointer.x) / dt;
        this.pointer.vy = (event.clientY - this.pointer.y) / dt;
      }
      this.pointer = Object.assign(this.pointer || { vx: 0, vy: 0 }, { x: event.clientX, y: event.clientY, t: now, fresh: true });
    }, { passive: true });
    this.stage.addEventListener('pointerleave', () => { this.pointer = null; }, { passive: true });
    document.addEventListener('visibilitychange', () => { if (!document.hidden && this.visible) this.start(); });
  }

  start() {
    if (this.running) return;
    this.running = true;
    this.prev = performance.now();
    const loop = (now) => {
      if (!this.visible || document.hidden) { this.running = false; return; }
      const dt = clamp((now - this.prev) / 1000, 1 / 240, 1 / 30);
      this.prev = now;
      this.frame(dt);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }

  frame(dt) {
    this.time += dt;
    const live = this.items.filter((it) => it.ready && it.box.isConnected);
    // Die Leinwand deckt die Buehne ab (inset: 0); gemessen wird die Buehne,
    // weil OGL der Leinwand selbst eine feste Groesse ins style schreibt.
    const cr = this.stage.getBoundingClientRect();
    if (!cr.width || !cr.height) return;
    if (Math.abs(cr.width - (this.size?.[0] || 0)) > 0.5 || Math.abs(cr.height - (this.size?.[1] || 0)) > 0.5) {
      this.renderer.setSize(cr.width, cr.height);
      this.size = [cr.width, cr.height];
    }

    // 1. Lesen (Layout), dann 2. rechnen, dann 3. schreiben und zeichnen.
    const pointer = this.pointer;
    for (const it of live) {
      const br = it.box.getBoundingClientRect();
      it.off = !br.width || !br.height;
      if (it.off) continue;
      const pad = parseFloat(getComputedStyle(it.box).paddingTop) || 0;
      it.px = br.left + br.width / 2 - cr.left;
      it.py = br.top + pad - cr.top;
      // Fuer die Physik zaehlt die Bewegung auf dem Bildschirm: Seite scrollen
      // bewegt Buehne und Teil gemeinsam, ist aber trotzdem Fahrt.
      it.qx = br.left + br.width / 2;
      it.qy = br.top + pad;
      // Bildflaeche wie im CSS (object-fit: contain, oben mittig), nicht die ganze Box.
      const [ox, oy] = this.offset(it.img, it.el);
      const bw = it.img.offsetWidth, bh = it.img.offsetHeight;
      const sc = Math.min(bw / it.natural[0], bh / it.natural[1]);
      const cw = it.natural[0] * sc, ch = it.natural[1] * sc;
      const cx0 = ox + (bw - cw) / 2;
      it.up = this.fitHanger(it, cx0, oy, cw, ch);
      it.rect = [cx0 + (it.fitDx || 0) - it.el.offsetWidth / 2, oy - it.up, cw, ch];
      it.alpha = parseFloat(getComputedStyle(it.el).opacity);
      if (it.follow) it.followBox = [it.el.offsetLeft, it.el.offsetTop, it.el.offsetWidth, it.el.offsetHeight];
      it.st = this.state(it);
      it.base = this.baseTurn(it);
      if (it.list && it.list.scrollWidth > it.list.clientWidth + 1) {
        const lr = it.list.getBoundingClientRect();
        it.clip = [lr.left - cr.left, lr.right - cr.left];
      } else it.clip = null;
      it.hit = pointer && pointer.fresh && Math.abs(pointer.x - (br.left + br.width / 2)) < br.width * 0.45 && pointer.y > br.top && pointer.y < br.bottom;
    }

    for (const it of live) {
      if (it.off) continue;
      const k = it.kind;
      // Geschwindigkeit und Beschleunigung des Aufhaengepunkts (geglaettet).
      // Spruenge (Fenstergroesse, Anker, Layoutwechsel) sind keine Fahrt.
      if (it.last && Math.hypot(it.qx - it.last[0], it.qy - it.last[1]) > 260) it.last = null;
      if (it.last) {
        const raw = [clamp((it.qx - it.last[0]) / dt, -4200, 4200), clamp((it.qy - it.last[1]) / dt, -4200, 4200)];
        const nv = [it.vel[0] + (raw[0] - it.vel[0]) * ease(14, dt), it.vel[1] + (raw[1] - it.vel[1]) * ease(14, dt)];
        const ra = [(nv[0] - it.vel[0]) / dt, (nv[1] - it.vel[1]) / dt];
        it.acc = [it.acc[0] + (ra[0] - it.acc[0]) * ease(20, dt), it.acc[1] + (ra[1] - it.acc[1]) * ease(20, dt)];
        it.vel = nv;
      }
      it.last = [it.qx, it.qy];
      const len = Math.max(it.rect[3] * 0.55, 80);

      // Pendel in der Bildebene: Fahrtwind (Geschwindigkeit) plus Traegheit (Beschleunigung).
      const wind = Math.sin(this.time * 0.7 + it.seed) * 0.006 + Math.sin(this.time * 1.9 + it.seed * 2) * 0.003;
      const eq = clamp(it.vel[0] * k.drag, -k.maxSwing * 0.7, k.maxSwing * 0.7) + wind + (it.st.front ? 0 : k.baseZ);
      it.swing.v += (-k.k * (it.swing.x - eq) - k.c * it.swing.v + (it.acc[0] / len) * k.couple) * dt;
      it.swing.x += it.swing.v * dt;
      it.swing.x = Math.tanh(it.swing.x / k.maxSwing) * k.maxSwing;

      // Senkrecht (Seite scrollen): Saum flattert nach vorn, kaum Richtung Wand.
      const cap = k === KIND.cap ? 0.35 : 1;
      const eqT = clamp(-it.vel[1] * k.drag * 1.8, -0.08, 0.5) * cap;
      it.tilt.v += (-k.k * 0.9 * (it.tilt.x - eqT) - k.c * 1.1 * it.tilt.v + (-it.acc[1] / len) * k.couple * 0.7 * cap) * dt;
      it.tilt.x += it.tilt.v * dt;
      // Weiche Grenzen statt Anschlag: Richtung Wand kaum, nach vorn deutlich.
      it.tilt.x = it.tilt.x < 0 ? -0.1 * Math.tanh(-it.tilt.x / 0.1) : 0.55 * Math.tanh(it.tilt.x / 0.55);
      // Ruck nach oben oder unten: Der Haken hopst auf der Stange, jedes Teil
      // schaukelt dabei ein wenig zu seiner Seite.
      it.swing.v += it.sway * Math.min(Math.abs(it.acc[1]), 30000) / len * k.couple * 0.22 * dt;

      // Maus streift durch: anstossen.
      if (it.hit) it.swing.v = clamp(it.swing.v - pointer.vx * 0.00055, -3, 3);
      // Auswahl: einmal kraeftig anschubsen.
      if (it.st.picked && !it.picked) it.swing.v += (it.swing.x > 0 ? -1 : 1) * 1.2;
      it.picked = it.st.picked;

      // Zustaende (Drehen nach vorn, anheben) als Feder mit leichtem Ueberschwingen.
      const front = it.st.front;
      spring(it.turn, front ? 0 : it.base, 150, 17, dt);
      spring(it.lift, it.st.picked ? k.pickLift : (front ? k.hoverLift : 0), 150, 17, dt);
      spring(it.liftY, it.st.picked ? k.liftY[1] : (front ? k.liftY[0] : 0), 150, 17, dt);
      spring(it.scale, it.st.picked ? k.scale[1] : (front ? k.scale[0] : 1), 150, 17, dt);
    }
    if (pointer) pointer.fresh = false;

    // Schreiben: Buegel, Etiketten und Trefferflaeche folgen dem Stoff.
    for (const it of live) {
      if (it.off) continue;
      const k = it.kind;
      const transform = `perspective(${k.persp}px) translateY(${it.liftY.x.toFixed(2)}px) rotateZ(${it.swing.x.toFixed(4)}rad) rotateX(${(it.tilt.x * 0.5).toFixed(4)}rad) rotateY(${it.turn.x.toFixed(4)}rad) translateZ(${it.lift.x.toFixed(2)}px) scale(${it.scale.x.toFixed(4)})`;
      it.el.style.transform = transform;
      if (it.follow) {
        const f = it.follow.style;
        const [x, y, w, h] = it.followBox;
        f.left = `${x}px`; f.top = `${y}px`; f.width = `${w}px`; f.height = `${h}px`;
        f.transform = transform;
        f.opacity = it.alpha;
        it.follow.classList.toggle('is-picked', it.st.picked);
        it.follow.classList.toggle('is-front', it.st.front);
        it.follow.classList.toggle('is-focus', it.st.focus);
      }
    }

    // Zeichnen: erst alle Schatten, dann die Teile (das vordere zuletzt).
    const gl = this.gl;
    const dpr = this.renderer.dpr;
    this.renderer.setViewport(this.renderer.width * dpr, this.renderer.height * dpr);
    gl.clear(gl.COLOR_BUFFER_BIT);
    const order = live.filter((it) => !it.off).sort((a, b) => (a.lift.x + (a.st.front ? 500 : 0) - a.liftY.x) - (b.lift.x + (b.st.front ? 500 : 0) - b.liftY.x));
    const uni = this.program.uniforms;
    uni.uCanvas.value = [cr.width, cr.height];
    uni.uTime.value = this.time;
    for (const pass of [1, 0]) {
      for (const it of order) {
        if (it.off || it.alpha < 0.01) continue;
        const k = it.kind;
        if (it.clip) {
          gl.enable(gl.SCISSOR_TEST);
          const x0 = Math.max(0, it.clip[0]), x1 = Math.min(cr.width, it.clip[1]);
          gl.scissor(Math.round(x0 * dpr), 0, Math.max(0, Math.round((x1 - x0) * dpr)), Math.round(cr.height * dpr));
        } else gl.disable(gl.SCISSOR_TEST);
        uni.tMap.value = it.texture;
        uni.uPivot.value = [it.px, it.py];
        uni.uImg.value = it.rect;
        uni.uTurn.value = it.turn.x;
        uni.uLift.value = it.lift.x;
        uni.uLiftY.value = it.liftY.x;
        uni.uScale.value = it.scale.x;
        uni.uSwing.value = it.swing.x;
        uni.uTilt.value = it.tilt.x * 0.5;
        uni.uBendX.value = clamp(it.swing.v * 0.05, -0.14, 0.14);
        uni.uBendZ.value = clamp(it.tilt.x * 0.4 + it.tilt.v * 0.05, -0.05, 0.22);
        uni.uRipple.value = Math.min(0.03, 0.0035 + (Math.abs(it.swing.v) + Math.abs(it.tilt.v)) * 0.008) * k.flex;
        uni.uDepth.value = k.depth;
        uni.uZ0.value = it.z0 || 0;
        uni.uPersp.value = k.persp;
        uni.uFlex.value = k.flex;
        uni.uShadow.value = pass;
        uni.uShadowOff.value = [6 + it.swing.x * 18, 10];
        uni.uAlpha.value = it.alpha;
        uni.uTexel.value = it.texel;
        this.mesh.draw();
      }
    }
    gl.disable(gl.SCISSOR_TEST);
  }
}

function boot() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  document.querySelectorAll('[data-cloth-root]').forEach((root) => {
    if (root.__cloth) { root.__cloth.scan(); return; }
    try { root.__cloth = new ClothStage(root); } catch (error) { /* CSS-Fassung bleibt */ }
  });
}

window.RascalsCloth = { boot };
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
document.addEventListener('shopify:section:load', boot);
