# Folie 22: Langarm-Sportshirt weiß, eng, Raglan (nur Vorderseite, Katalogbild 327 x 360 Pixel)

Baut auf `folie21` auf. Ablauf im Arbeitsordner: `vor.py` → `form.py` → `rueckfoto.py` → `form.py` → `bash grau.sh` (Form) → `bash ans.sh p1` (nur Browser, mit Helligkeitsmessung) → `bash bau.sh qa1` (alles) → `python3 vgl.py ziel.jpg`. Werte stehen in `env.sh`.

- **Freistellung von Hand**: Die Automatik lief in die grauen Ränder. Die Konturen stehen in `vor.py` (`KA`) und rasten auf die dunkle Außenlinie ein (`kanten.npz`).
- **Unterarm** nach vorn gebeugt (`TEE_BEUGE`), Querschnitt voller (`TEE_AV`, `TEE_AH`).
- **Falten um den Ärmel** (`_falte` in `textur.py`): Höhenprofil aus dem Foto, stetig über die Außennaht gerechnet, auch im Texturrand. Sonst entsteht dort eine gepunktete Linie.
- **Achsel**: graue Fläche weich aufhellen (`TEE_AP`), Schlitz schmal und dunkel (`TEE_AK`, `TEE_AW`).
- **Innenlage in der Ansicht**: Tiefenversatz 1/20 (`ansicht/main.js`). 4/40 reißt den Halsausschnitt bei kleiner Bildgröße auf, ohne Versatz erscheinen dunkle Punkte an den Ärmelkanten.
- **Nach Änderungen an `masse.py` immer `form.py` neu laufen lassen**; `bau.sh` macht das jetzt selbst.
- Rücken und Seiten sind ergänzt, der Katalog zeigt sie nicht.
