"""Macht ein aus Blender exportiertes GLB browserfest.
1. Blender exportiert 'Sheen Weight' nicht; KHR_materials_sheen steht dann auf 1.0 (grauer Schimmer). -> sheenColorFactor = SHEEN
2. Bildmodus CLIP gibt es in glTF nicht, der Rand wird verschmiert. -> Bilder von BLEND-Materialien bekommen ringsum
   einen Rand P (transparent bzw. neutrale Normale), die UVs dieser Flaechen werden passend verkleinert.
3. Dunkle Stofffarben zeigen nach der WebP-Kompression Bloecke. -> Textur wird aufgehellt gespeichert,
   baseColorFactor dunkelt sie wieder ab (Bild bleibt gleich, Kompressionsfehler schrumpfen).
Aufruf: python3 glb_browserfest.py ein.glb aus.glb [SHEEN=0.08]   (nur einmal je Datei anwenden)"""
import io, json, struct, sys
import numpy as np
from PIL import Image
P = 0.12
b = open(sys.argv[1], 'rb').read(); sheen = float(sys.argv[3]) if len(sys.argv) > 3 else 0.08
n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); o = 20 + n
bn = struct.unpack('<I', b[o:o + 4])[0]; bin_ = bytearray(b[o + 8:o + 8 + bn])
fertig = set(); fuv = set()


def bild(tex, farbe):
    t = j['textures'][tex['index']]; i = t.get('extensions', {}).get('EXT_texture_webp', t)['source']
    if i in fertig: return
    fertig.add(i); im = j['images'][i]; v = j['bufferViews'][im['bufferView']]; s = v.get('byteOffset', 0)
    a = Image.open(io.BytesIO(bytes(bin_[s:s + v['byteLength']]))).convert('RGBA' if farbe else 'RGB'); w, h = a.size
    dx, dy = round(w * P), round(h * P)
    if farbe:
        p = np.pad(np.array(a), ((dy, dy), (dx, dx), (0, 0)), mode='edge')
        m = np.zeros(p.shape[:2], bool); m[dy:dy + h, dx:dx + w] = True; p[~m, 3] = 0; neu = Image.fromarray(p)
    else:
        neu = Image.new('RGB', (w + 2 * dx, h + 2 * dy), (128, 128, 255)); neu.paste(a, (dx, dy))
    q = io.BytesIO(); f = im['mimeType'].split('/')[1].upper()
    neu.save(q, f, **(dict(quality=94, method=6, **({'exact': True} if farbe else {})) if f == 'WEBP' else {}))
    while len(bin_) % 4: bin_.append(0)
    v['byteOffset'] = len(bin_); v['byteLength'] = len(q.getvalue()); bin_.extend(q.getvalue())
    print(im.get('name'), (w, h), '->', neu.size)


for k, m in enumerate(j['materials']):
    e = m.get('extensions', {}).get('KHR_materials_sheen')
    if e: e['sheenColorFactor'] = [sheen] * 3
    t = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if m.get('alphaMode') != 'BLEND' or not t: continue
    bild(t, True)
    if 'normalTexture' in m: bild(m['normalTexture'], False)
    for me in j['meshes']:
        for pr in me['primitives']:
            if pr.get('material') != k: continue
            x = pr['attributes']['TEXCOORD_0']
            if x in fuv: continue
            fuv.add(x); ac = j['accessors'][x]; v = j['bufferViews'][ac['bufferView']]
            assert ac['componentType'] == 5126, 'UV muss float sein (vor quantize anwenden)'
            st = v.get('byteStride', 8) // 4; s = v.get('byteOffset', 0) + ac.get('byteOffset', 0)
            u = np.frombuffer(bin_, np.float32, (ac['count'] - 1) * st + 2, s).copy()
            for c in (0, 1): u[c::st] = (u[c::st][:ac['count']] + P) / (1 + 2 * P)
            bin_[s:s + u.nbytes] = u.tobytes()
            if 'min' in ac:
                for q_ in ('min', 'max'): ac[q_] = [(z + P) / (1 + 2 * P) for z in ac[q_]]
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
hell = {}
for m in j['materials']:
    pb = m.get('pbrMetallicRoughness', {}); t = pb.get('baseColorTexture')
    if m.get('alphaMode') == 'BLEND' or not t: continue
    t = j['textures'][t['index']]; i = t.get('extensions', {}).get('EXT_texture_webp', t)['source']
    if i not in hell:
        im = j['images'][i]; v = j['bufferViews'][im['bufferView']]; s = v.get('byteOffset', 0)
        a = lin(np.array(Image.open(io.BytesIO(bytes(bin_[s:s + v['byteLength']]))).convert('RGB')) / 255.); k = np.percentile(a.reshape(-1, 3), 99.8, axis=0) * 1.6
        hell[i] = None
        if k.max() < .5:
            q = io.BytesIO(); Image.fromarray((srgb(np.clip(a / k, 0, 1)) * 255).round().astype(np.uint8)).save(q, 'PNG'); im['mimeType'] = 'image/png'
            while len(bin_) % 4: bin_.append(0)
            v['byteOffset'] = len(bin_); v['byteLength'] = len(q.getvalue()); bin_.extend(q.getvalue()); hell[i] = k; print(im.get('name'), 'aufgehellt, Faktor', k.round(4))
    if hell[i] is not None:
        f = pb.get('baseColorFactor', [1, 1, 1, 1]); pb['baseColorFactor'] = [float(f[c] * hell[i][c]) for c in range(3)] + [f[3]]
while len(bin_) % 4: bin_.append(0)
j['buffers'][0]['byteLength'] = len(bin_); J = json.dumps(j, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4)
open(sys.argv[2], 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(J) + len(bin_)) + struct.pack('<I4s', len(J), b'JSON') + J + struct.pack('<I4s', len(bin_), b'BIN\0') + bin_)
