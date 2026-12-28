# Folie 25: Muskelshirt weiß, ärmellos (nur Vorderseite, Katalogbild 204 x 360 Pixel)

`mix.py` erzeugt `form.py` aus `folie17` (Armloch) und `folie21` (Körper, Kragen). Es liest `../sh17/form.py` und `../sh21/form.py`, im Repo sind das die Ordner `folie17` und `folie21`. Änderungen an der Form immer in `mix.py`, dann `python3 mix.py`.

Ablauf: `vor.py` → `form.py` → `rueckfoto.py` → `form.py` → `bash grau.sh` → `bash ans.sh p1` (nur Browser) → `bash bau.sh qa1` (alles) → `python3 vgl.py ziel.jpg`. Werte in `env.sh`.

Was hier neu ist und für andere ärmellose Teile gilt:

- **Umriss am Armlochboden** (`_uform`): Vorder- und Hinterkante liegen näher an der Kamera als die Seitennaht und stehen dadurch im Bild rund 5 mm über. Das wird herausgerechnet, sonst entsteht eine Ecke.
- **Stoff am Kragen**: fiel neben der Naht 5 bis 7 mm steil ab, von der Seite sah das wie ein Spalt aus. Er läuft jetzt über 34 mm flach aus.
- **Armlochrand** (`bau.py`): ein Streifen, der 2 mm nach innen umschlägt, Umlaufsinn rechnerisch (`zu`). Der Außenstoff ist einseitig (`use_backface_culling`), das verhindert den hellen Pixelsaum an fernen Kanten.
- **`textur.py`** ist neu und kurz: Falten aus dem Foto, über die Seitennaht weitergeführt, Nähte gezeichnet.
- Rücken und Seiten sind ergänzt, der Katalog zeigt sie nicht.
