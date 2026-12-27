# Folie 17: ärmelloses Shirt (BY436)

Beide Seiten sind im Katalog fotografiert, deshalb kommen Form, Stoff und Druck vorn und hinten aus dem Foto.

Ablauf (im Arbeitsordner, das Katalogfoto liegt als `../k17_6.png` daneben):

1. `python3 -I vor.py`: trennt Vorder- und Rückseite, nimmt den Druck heraus, erzeugt die Abziehbilder.
2. `bash grau.sh`: schnelle graue Formvorschau (Winkel über `ANGS="0 2"`).
3. `bash bau.sh <ordner>`: voller Bau, Webversion, Browserbilder und Prüfordner. Werte stehen in `env.sh`.

Was hier anders ist als bei den Shirts mit Ärmeln:

- `masse.py`: Armlochkanten vorn und hinten einzeln gemessen und geglättet. Den hinteren Saum an der hellen Stoffkante messen, nicht an der dunklen Kante darunter, denn das ist die Innenseite des Vordersaums.
- `form.py`: Armloch wird am Ende als geschlossene Schlaufe über beide Nähte geglättet, sonst läuft es unten spitz zu. Taille in der Seite höchstens 5 bis 7 % einziehen.
- `textur.py`: Linienfilter entfernt Faltenkanten an der Flanke. Schwelle nicht senken, sonst verschwindet die Waschung.
