# Folie 62: T-Shirt schwarz mit Helm-Motiv (Vorlage: getragenes Shirt)

Das Katalogbild zeigt das Shirt an einer Person, leicht gedreht, vorn und hinten nebeneinander. Verwendet werden nur Stoff und Druck.

Ablauf im Arbeitsordner: `vor.py` → `bash grau.sh` (Form prüfen) → `bash schnell.sh p1` (nur Browser) → `python3 -I lupe.py p1` (aufgehellte Ausschnitte) → `bash bau.sh qa1` (alles). Werte stehen in `env.sh`.

- **Getragenes Foto begradigen:** `masse.py` enthält zwei Sätze Kanten: `FP`/`BP` sind im Foto gemessen, `F`/`B` ist der gerade, symmetrische Schnitt. `vor.py` verzieht das Foto mit demselben Gitter vom einen auf den anderen. Den Zielschnitt nicht eins zu eins vom Körper übernehmen: Bauch und hängende Schultern gehören zur Person. Seiten fast gerade, Schulter gerade mit leichtem Knick an der Ärmelnaht.
- Ärmel hinten sind im Foto abgeschnitten und kommen gespiegelt von der Vorderseite.
- Schwarzer Stoff hat im Foto nur Werte von 0 bis 30. `ton()` hebt die Schatten an und zeichnet JPEG-Blöcke weich.
- **Druck** nie über das verzogene Bild holen, sonst verbiegt sich die Schrift. Er wird direkt aus dem Foto freigestellt und mit einheitlichem Maßstab aufgelegt. `gerade()` in `textur.py` legt ihn als ebenes Bild von vorn auf, dann bleibt Schrift auch neben der Schulter gerade.
- Das kleine Brustlogo ist im Foto nur 70 Pixel breit. Es kommt aus der sauberen Vorlage der Folie 61 (`logo61.png`, dasselbe Vereinslogo), Größe und Lage sind im Foto gemessen.
- Ein Brustprofil mit Delle hebt `form.py` auf die konvexe Hülle jeder Spalte.
- **`ruhe.py`** ist der letzte Schritt der Form: Saum im Umlauf voller, danach Umriss von Ärmeln, Achsel und Bauch entspannen (nur in Normalenrichtung, damit die Textur liegen bleibt). Das nimmt Knicke aus dem Umriss, die auf hellem Grund sofort auffallen. Für weitere Shirts wiederverwendbar.
- `netzpruef.py` prüft das fertige Netz („mehrfach 0“ ist richtig).
