# Folie 53: T-Shirt weiß mit Helmlogo

Grundlage ist Folie 61. Ablauf im Arbeitsordner: `vor.py` → `form.py` → `rueckfoto.py` → `form.py` → `bash grau.sh` (Form prüfen) → `bash schnell.sh p1` (nur Browser) → `bash bau.sh qa1` (alles). Werte stehen in `env.sh`.

- Weißer Stoff: `vor.py` verstärkt den Kontrast des Fotos (E = 60·(p/233)^4,5), damit alle Werte der dunklen Shirts passen. `textur.py` rechnet das am Ende wieder zurück (`WE`).
- `front2.npy` ist das Foto in doppelter Auflösung. `textur.py` holt daraus Korn und Stiche.
- Weiß braucht einen dunkleren Hintergrund und weicheres Licht (`dir`, `hemi`, `himmel`, `boden` in `ansicht/bau.py`). `ton.py qa1` vergleicht die Helligkeitsverteilung mit dem Foto.
- Auf Weiß fallen Knicke auf, die auf Schwarz unsichtbar sind. `form.py` glättet deshalb die Tiefe unter den Halsecken gitterunabhängig (`flaeche`), verteilt die Maschen an der Seite gleichmäßig, entwirrt umgeklappte Maschen und lässt die Taillenfalte schräg auslaufen.
- Einzelne Pixelinseln stören: in `feld()` zählt nur die größte zusammenhängende Fläche je Teil, sonst wird das Gleichungssystem singulär und die Front flach.
- Webp nur einmal komprimieren (Qualität 95, danach `--texture-compress false`). Doppelte Kompression löscht das Gestrick auf Weiß komplett. `TEE_KORN` in `textur.py` stellt die Stärke des Gestricks ein.
- Der Kragen braucht rundum einen Ton (`KN`). Fotostücke an den Schultern (`ins==7`) geben sonst graue Ecken.
- `netzpruef.py` prüft das fertige Netz („mehrfach 0“ ist richtig).
- Rücken und Seiten sind rekonstruiert, ohne Druck. Das eingewebte Halsetikett fehlt absichtlich.
