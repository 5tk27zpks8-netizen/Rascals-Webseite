# Entscheidungen

| Datum | Entscheidung | Grund |
|---|---|---|
| 2026-12-19 | Projekt liegt in `teamshop-3d/` im Repo der Vereinswebseite | Das Repo-Root ist bereits eine Vinext-App; ein Unterordner verhindert Konflikte bei Abhängigkeiten, Lint und Build. Alle Pfade aus dem Briefing gelten relativ zu diesem Ordner. |
| 2026-12-19 | Eigene Skills und Agenten im Repo-Root `.claude/` | Nur dort lädt Claude Code sie in dieser Sitzung. |
| 2026-12-19 | Eingaben schreibgeschützt (`chmod a-w`), Prüfsummen notiert; Videos und PPTX nicht im Git | Originale dürfen nie verändert werden; die Videos sind Fremdmaterial und groß. |
| 2026-12-19 | Schriften: **Graduate** (College-Headlines) und **Manrope** (Fließtext), beide SIL OFL, selbst gehostet | Freie Lizenz, passt zu College/Sport; ruhige Grotesk für Text. |
| 2026-12-19 | Motive von Folie 64 per Luminanz-Schlüssel freigestellt (Schwarz → transparent) statt rembg | rembg schnitt Buchstaben und dunkle Helmteile ab. Der Schlüssel entspricht dem Druck auf dunklem Stoff. |
| 2026-12-19 | Reine Schriftzüge ohne Vorlage in Graduate gesetzt | Keine Freihand-Nachzeichnung von Bildmotiven; siehe KATALOG-LUECKEN.md. |
| 2026-12-19 | Stofffarbe = Median der Stoffpixel im Katalogbild; Ausnahme Folie 24 (Foto zu dunkel, laut Text weiß) | Bild hat Vorrang, aber Belichtungsfehler werden nicht übernommen. |
| 2026-12-19 | Preise/Größen nur aus `katalog/preise-und-groessen.csv`, im Build per Zod geprüft | Nichts erfinden; Vereinsvorstand kann die CSV ohne Programmierung pflegen. |
| 2026-12-19 | Dauer der Bewegungen aus §6, Reihenfolge und Überlappung aus den Videos | Reels sind beschleunigt. |
| 2026-12-19 | Modul F: Außenszene (Nacht, Regen, Rolltor) nur nach Briefingtext | Video 00-14-58 beginnt bereits im Laden. |
| 2026-12-19 | 3D-Kleidung aus SDF-Schnittformen (numpy) → Marching Cubes → kurzer Blender-Cloth-Fall am Bügel | Kein Kauf-/Stockmodell nötig, Proportionen je Schnitt als Parameter steuerbar, alles headless reproduzierbar (`npm run modelle`). |
| 2026-12-19 | scikit-image und scipy in die bpy-Umgebung installiert (`uv pip`, PyPI) | Marching Cubes und Volumen-Abtastung; reine Rechenbibliotheken, BSD-Lizenz. |
| 2026-12-19 | Bügel je Grundschnitt passend zur Schulterlinie, Haken als eigenes Objekt; beim Hoodie läuft der Haken vor der Kapuze durch den Halsausschnitt | Briefing §5 (getrennte Objekte); Haken dreht im Detail nicht mit. |
| 2026-12-19 | Motive als Decals zur Laufzeit (three `DecalGeometry`) statt eingebackener Texturen | Ein Grundmodell trägt beliebig viele Produkte; Druck/Stick/Patch bekommen je eigene Normalmap und Glanz. |
| 2026-12-19 | Stofftexturen als WebP statt KTX2 | `toktx`/KTX-Software ist in der Umgebung nicht verfügbar; WebP ist überall dekodierbar. Umstellung auf KTX2 ist ein reiner Exportschritt. |
| 2026-12-19 | College-Schrift (Graduate) per Füllrand verdickt (`fett` in motive.json) | Graduate ist dünner als der Katalogschriftzug; keine andere Schrift nötig. |
| 2026-12-19 | Cap-Paneelnähte und Ösen werden im Shader aus der Position berechnet | Scharf und gerade unabhängig von der Netzauflösung (Runde 1: wellige Nähte). |
| 2026-12-19 | Washed-Optik prozedural im Shader (feine Sprenkel + Ausbleichen an Nähten) | Gekachelte Textur wirkte wie Marmor (Runde 1). |
| 2026-12-19 | Prüfseite `qa.html?id=…` für Bögen; Kopfbedeckungen 14° von oben wie im Katalog | Gleicher Renderweg wie der Shop, reproduzierbare Aufnahmen. |
| 2026-12-19 | Druckvorlagen `assets-src/motive/` nicht im Repo (aus Katalog reproduzierbar), Web-Motive in `public/motive/` schon | 14 MB Zwischenstand gespart. |
| 2026-12-19 | College-Schriftzug: Buchstaben einzeln schmal/hoch skaliert (`glyphX`/`glyphY`), Kontur danach per Dilatation | Runde 3: dicke, mitgestreckte Kontur wirkte schlechter; Katalog zeigt schmale, hohe Buchstaben mit dünner dunkelroter Kante. |
| 2026-12-19 | Vertexfarbe Alpha = 1 − Nähfaden; Shader zeichnet gestrichelte, hellere Steppnähte | Steppnähte sollen als Faden sichtbar sein, nicht nur als dunkle Rille. |
| 2026-12-19 | Stickerei: Satinstich je Garnfarbe mit eigener Richtung, Kontur quer zur Kante, Fuge an Farbwechseln | Runde 3: einheitliches Diagonalmuster las sich als Punktraster. |
| 2026-12-19 | Taschen-Nähte in der Vorderansicht (2D-Abstand) statt 3D-Abstand zur Taschenplatte | Auf der Taschenfläche ist der 3D-Abstand überall 0, die ganze Tasche wurde zur Naht. |
| 2026-12-19 | Rückendruck Folie 16 als eigenes grauweißes Motiv | Auf gewaschenem Schwarz wirkt der Druck im Katalog grauweiß; Folie 27 nutzt weiterhin Weiß. |
| 2026-12-19 | Laufband liegt in der Bühne hinter dem Canvas | Teile hängen davor wie im Referenzvideo; im Detail verdeckt es das Teil nicht. |
| 2026-12-19 | Texturklone teilen nur die Bildquelle und werden erst nach dem Laden hochgeladen | `clone()` markiert sofort zum Hochladen und erzeugt Konsolenwarnungen. |
| 2026-12-19 | Grundschnitte ab Runde 6 klassisch als Quad-Netz statt SDF + Marching Cubes (Entscheidung des Nutzers nach Pilot-Runde 5) | Nach 5 Runden blieb kein Pilot ≥ 8/10. Die Mängel kamen aus dem Voxelnetz: Sägezahnkanten, geschlossene Ärmelenden, verwaschene Nähte, Moiré nach dem Dezimieren. Im Quad-Netz liegen die Nähte auf Kantenschleifen, Ärmel und Kapuze sind echte offene Teile, Tasche und Säume haben eigenen Stoff. |
| 2026-12-19 | Nähte als Abstand statt als Maske: Abstand zur Naht (Farbe B), zur abgesteppten Naht (Farbe A), zum Saum und zur Tasche (UV 2) | Der Shader zieht Rille und Steppfaden scharf aus dem linear interpolierten Abstand, unabhängig von der Netzdichte. Die Steppabstände kommen je Grundschnitt aus `bases.json`. |
