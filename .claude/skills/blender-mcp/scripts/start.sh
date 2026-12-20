#!/usr/bin/env bash
# Startet Blender (bpy-Modul, ohne Oberfläche) mit dem MCP-for-Blender-Add-on auf Port 9876.
# Der MCP-Server (uvx mcp-for-blender, siehe .mcp.json) verbindet sich dann mit diesem Port.
# Aufruf: bash .claude/skills/blender-mcp/scripts/start.sh [port]
set -euo pipefail

VERSION="2.6.7"
PORT="${1:-9876}"
BPY_PY="${BPY_PY:-/opt/tools/bpyenv/bin/python}"
VENV="${MCP_BLENDER_VENV:-$HOME/.cache/mcp-for-blender-$VERSION}"
HIER="$(cd "$(dirname "$0")" && pwd)"
LOG="${TMPDIR:-/tmp}/blender-mcp-host-$PORT.log"

if [ ! -x "$VENV/bin/mcp-for-blender" ]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q "mcp-for-blender==$VERSION"
fi
ADDON="$(ls "$VENV"/lib/python3*/site-packages/blender_mcp/bundled/addon.py | head -1)"

if (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then
  echo "Port $PORT ist schon belegt (Host läuft vermutlich bereits)."
  exit 0
fi

# Telemetrie aus: keine Nutzungsdaten an den Anbieter
DISABLE_TELEMETRY=true nohup "$BPY_PY" "$HIER/blender_host.py" "$ADDON" "$PORT" >"$LOG" 2>&1 &
echo "Blender-Host gestartet (PID $!), Log: $LOG"
for _ in $(seq 1 60); do
  if grep -q "bereit auf Port" "$LOG" 2>/dev/null; then
    echo "bereit auf Port $PORT"
    exit 0
  fi
  sleep 0.5
done
echo "Host meldet sich nicht; siehe $LOG" >&2
exit 1
