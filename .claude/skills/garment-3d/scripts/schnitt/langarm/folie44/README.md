# Folie 44: Hoodie Navy mit Logo (nur Vorderseite im Katalog)

Gleicher Ablauf wie `../folie45/README.md`. Hier steht nur, was anders ist.

- `mess.py` legt zusätzlich die Kapuze und die Bauchtasche ab (Wörterbuch `H`: Außen- und Innenkanten, Nähte, Tasche `T`, Überlappung `FAL`).
- `haube.py` baut die Kapuze aus Säulen entlang der Fotolinien: außen (`OUT`) und innen (`INN`). Die Rückseite kommt aus Profiltabellen, weil das Foto sie nicht zeigt. `zug()` legt Zugfalten an. Am hinteren Umriss stecken die Falten fast nur in Schattierung und Normalen (`FZL`), sonst sieht die Kapuze von der Seite beulig aus.
- Reihenfolge: `form.py`, `rueck.py`, `form.py`, dann `haube.py`. `bau.sh` und `schnell.sh` machen das so.
- `vis.py` berechnet, welche Teile der Kapuze das Foto wirklich zeigt. Nur dort kommt die Textur aus dem Foto, sonst aus erzeugtem Stoff.
- `hv.py`: schnelle Grauansicht der Kapuze aus 8 Richtungen (`z.png`, etwa 75 s). Vor jedem vollen Durchlauf ansehen.
- `form.py`: `tasche()` hebt die Bauchtasche an, `achsel_glatt()` glättet die Tiefe um die Achseln. Ohne das gibt es dort schwarze Punkte und helle Einzelpixel.
- `textur.py`: `AXA` steuert die Aufhellung der Ärmelachse. Zu hoch ergibt einen hellen Fleck am Oberarm.
- `druck.py` nimmt das Vereinslogo als Vorlage, wie bei Folie 45.
- Das gewebte Etikett im Kragen ist absichtlich nicht nachgebaut. Die Rückseite ist ergänzt und ohne Druck.
