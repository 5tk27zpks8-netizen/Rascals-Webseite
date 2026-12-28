# Folie 21: Sportshirt weiß, eng, Raglan (nur Vorderseite, Katalogbild 294 x 344 Pixel)

Baut auf `folie53` auf (weißer Stoff, gleiches Helmlogo als scharfes Decal). Ablauf im Arbeitsordner: `vor.py` → `form.py` → `rueckfoto.py` → `form.py` → `bash grau.sh` (Form) → `bash schnell.sh p1` (nur Browser) → `python3 -I ton.py p1` (Helligkeit) → `bash bau.sh qa1` (alles) → `python3 vgl.py ziel.jpg`. Werte stehen in `env.sh`.

- **Raglan auf dem Schnittgerüst mit Armloch**: Das Netz ist am Armloch geschlossen, sichtbar war nur der Sprung im Stoffbild. `textur.py` gleicht die Helligkeit beiderseits aller Nähte an („Nähte ohne Farbsprung“) und trägt das Stoffbild dort nach Raumlage auf. Danach wird nur die Raglannaht gezeichnet (vorn auf die Linie im Foto eingerastet).
- **Faltenbild aus dem Foto**: mittlere Größen kommen direkt aus dem Foto, feine nur dort, wo wirklich Falten sind (`TEE_E0`, `TEE_E1`). Eine harte Schwelle macht den Bauch wolkig.
- **Falten um die Seite**: Höhenprofil und Neigung werden neben der Naht abgelesen und über die Naht weitergeführt. Die Ablesestelle muss innerhalb der vollen Falte liegen.
- **Dunkle Einzelpixel**: Die Innenlage blitzte bei Kantenglättung durch. Sie ist jetzt einseitig (`use_backface_culling`).
- Der Fotorand hat eine dunkle Freistellkante: vor der Übernahme 11 Pixel nach innen ersetzen.
- `masse.py`: Die Zeilen ab „Raglannähte“ liest `textur.py` mit ein, dort nur `RAG` definieren.
- Rücken und Seiten sind ergänzt, der Katalog zeigt sie nicht.
