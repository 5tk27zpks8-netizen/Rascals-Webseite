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
