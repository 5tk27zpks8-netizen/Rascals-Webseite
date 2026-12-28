# Folie 19: Men's Prestige Polo (nur Vorderseite)

Baut auf den Polo-Skripten aus `folie18` auf. Neu sind Streifen an Kragen, Ärmeln und Nacken sowie das farbige Helmlogo.

Ablauf im Arbeitsordner: `vor.py` → beim ersten Mal `bash start.sh` → `bash grau.sh` (Form) → `python3 -I umriss.py grey0.png` (Abweichung vom Foto in Pixeln) und `python3 -I ganz.py` (Überlagerung) → `bash schnell.sh p1` (nur Browser) → `python3 -I mm.py p1` (Kragen neben dem Foto) → `bash bau.sh qa1` (alles). Werte stehen in `env.sh`.

- **Streifen** sind über die Bogenlänge ab der Außenkante gerechnet (Kragen 4,8/9,6/14,5 mm, Ärmel 5,2/10,4/15,3 mm), dadurch bleiben sie überall gleich breit.
- **Nackenband** ist eine eigene Fläche unter der Kragennaht. Die Enden müssen weit unter das Blatt laufen, sonst sieht man den Abschluss.
- **Kragenoberkante**: Von vorn wirkt die Mitte tiefer als die Ecken. Der Bogen in `polo.py` (`0.0066*sin`) gleicht das aus.
- **Farbe** erst im Browser messen und dann über `TEE_HELL`, `PO_INN`, `PO_ST0`, `PO_ST1` angleichen. Zielwerte sind die Mittelwerte im Foto.
- **Piqué**: Reines Gitter ergibt sichtbare Diagonalen. Verrauschte Phase und Stärke machen daraus feines Korn.
- **Knöpfe**: Zu viel Glanz lässt den Faden weiß aufleuchten (Rauheit .46, Glanz .17).
- **Ärmelsaum**: Die Unterkante braucht die Texturzeile vom Rand nach innen, sonst entsteht eine helle Linie.
- `form.py` verschweißt am Ende die Schulternaht und legt die Spitze des Ausschnitts auf eine Netzspalte.
- Das Größenschild „M“ ist absichtlich weggelassen.
