---
name: blender-mcp
description: Blender über MCP steuern (MCP for Blender, ahujasid) – Szenen abfragen, Python in Blender ausführen, Modelle und Ansichten prüfen. Läuft hier ohne Blender-Oberfläche im bpy-Modul. Für 3D-Modellbau und Darstellungsprüfung der Teamshop-Kleidung.
---

# Blender per MCP (MCP for Blender)

**Herkunft (geprüft am 20.12.2026):** Open Source, GPL-3.0-or-later, Siddharth Ahuja,
https://github.com/ahujasid/mcp-for-blender (rund 26.600 Sterne), Website https://www.mcp-for-blender.com,
PyPI-Paket `mcp-for-blender`. Eingesetzte Version: **2.6.7** (fest).

Zwei Teile:
1. **Blender-Add-on** (im Paket unter `blender_mcp/bundled/addon.py`): öffnet in Blender einen Socket
   (Port 9876) und führt die Befehle aus.
2. **MCP-Server** (`uvx mcp-for-blender`): Werkzeuge für Claude, verbindet sich mit dem Add-on.
   In `.mcp.json` im Repo-Stamm als Server `blender` eingetragen.

## Start in dieser Umgebung (ohne Blender-Programm)

Hier gibt es nur das Python-Modul `bpy` (`/opt/tools/bpyenv`), keine Blender-Oberfläche. Das Add-on
startet im Hintergrundmodus nicht von selbst, weil seine Befehle über `bpy.app.timers` laufen.
`scripts/blender_host.py` lädt das Add-on unverändert, öffnet den Socket und arbeitet die
Befehlsschlange selbst ab.

```bash
bash .claude/skills/blender-mcp/scripts/start.sh        # Host auf Port 9876
```

Danach stehen die Werkzeuge des MCP-Servers `blender` bereit. Der Server wird beim Sitzungsstart aus
`.mcp.json` geladen, also den Host vor dem Gebrauch starten. Getestet: `get_scene_info` und
`execute_blender_code` über den MCP-Server.

## Regeln für dieses Projekt

- **Telemetrie aus:** `DISABLE_TELEMETRY=true` steht in `.mcp.json` und im Startskript.
- **Nichts Kostenpflichtiges:** keine Premium-Funktionen, kein `generate_3d` (Meshy, Tripo,
  Hyper3D Rodin, Hunyuan3D), keine World-Labs-Welten, kein RenderBoy, keine API-Schlüssel.
- **Keine fremden Assets in Produkte:** Poly Haven, Sketchfab und Poly Pizza nur nach Rückfrage. Die
  Kleidung entsteht aus den Grundschnitten (`garment-3d`) und den Katalogbildern, nicht aus
  heruntergeladenen Modellen.
- `execute_blender_code` führt beliebiges Python aus; nur auf Dateien im Repo arbeiten.
- Die Animation des Shops läuft im Browser (three.js, GSAP, siehe `motion-system`). Blender dient
  hier dem Modellbau und der Sichtprüfung der Modelle, nicht der Shop-Animation selbst.

## Typische Nutzung

- Ein Modell laden und ansehen: `execute_blender_code` mit
  `bpy.ops.import_scene.gltf(filepath="teamshop-3d/.modelle-roh/hoodie.glb")`, danach `get_scene_info`
  oder `look` (Mehrfachansicht).
- Stoffsimulation oder Grundschnitt einzeln nachstellen, ohne den ganzen Build (`build_all.sh`) laufen
  zu lassen.
