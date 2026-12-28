# Folie 20: Polo-Shirt navy mit roter Knopfleiste (nur Vorderseite, getragenes Foto)

Baut auf `folie19` auf. Besonderheit: Das Katalogfoto zeigt eine Person im Shirt. `vor.py` legt das Foto auf das Schnittgerüst und nimmt Haut, Hose, Gürtel und Hintergrund heraus.

Ablauf im Arbeitsordner: `vor.py` → beim ersten Mal `bash start.sh` → `bash grau.sh` (Form) → `python3 -I umriss.py grey0.png` (Abweichung in Pixeln) → `bash schnell.sh p1` (nur Browser) → `python3 -I mm.py p1` (Kragen neben dem Foto), `python3 -I farbe_mess.py p1` (Farbwerte) → `bash bau.sh qa1` (alles). Werte stehen in `env.sh`.

- **Unteres Drittel**: Der Stoff war über dem Gürtel gerafft. Falten nicht spiegeln, das gibt ein X-Muster. Stattdessen laufen sie ab `YA` gestreckt nach unten aus, darunter liegt Korn mit dem Spektrum der Brust.
- **Saum**: Der untere Rumpf wird auf eine Ellipse gelegt, sonst sieht man von der Seite eine Delle in der Ecke.
- **Rote Leiste**: Farbe und Schattierung kommen aus `rot.npy` (Rotkanal des Fotos). Die Stoffkante am Ausschnitt muss von beiden Seiten sichtbar sein und darf nicht die dunkle Randzeile der Karte nutzen.
- **Bausch am Ärmel**: nach Abstand zum Saum in Metern rechnen, nicht nach Netzzeile, sonst laufen Schatten schräg über das Bündchen.
- **Kragenkarte**: `bau.sh` erzeugt sie selbst neu. Ohne Fotoanteil (`WF=0`) darf der Mittelwert nicht leer sein, sonst wird der Kragen schwarz.
- `strahl.py` zeigt per Sehstrahl, welches Teil an einer Bildstelle sichtbar ist.
- Rückseite und unterer Teil sind ergänzt, der Katalog zeigt sie nicht.
