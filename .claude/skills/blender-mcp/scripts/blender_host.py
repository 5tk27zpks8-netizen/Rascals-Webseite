"""Headless-Host für das MCP-for-Blender-Add-on: lädt das Add-on in das bpy-Modul,
startet den Socket-Server und arbeitet die Befehlsschlange ohne Blender-Oberfläche ab."""
import importlib.util
import os
import sys
import time

import bpy

addon_path, port = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 9876
spec = importlib.util.spec_from_file_location("blender_mcp_addon", addon_path)
mod = importlib.util.module_from_spec(spec)
sys.modules["blender_mcp_addon"] = mod
spec.loader.exec_module(mod)
try:
    mod.register()
except Exception as e:  # Panels/Preferences brauchen teils eine Oberfläche
    print("register:", type(e).__name__, e, flush=True)
srv = mod.BlenderMCPServer(host="127.0.0.1", port=port)
# start() bricht im Hintergrundmodus ab, weil dort keine bpy.app.timers laufen. Dieser Host arbeitet
# die Befehlsschlange selbst im Hauptthread ab; daher den Socket wie start() öffnen, ohne Timer.
import socket
import threading
srv.running = True
srv.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.socket.bind((srv.host, srv.port))
srv.socket.listen(5)
srv.server_thread = threading.Thread(target=srv._server_loop, args=(srv.socket,), daemon=True)
srv.server_thread.start()
print("bereit auf Port", port, flush=True)
while True:
    try:
        srv._drain_command_queue()
    except Exception as e:
        print("drain:", type(e).__name__, e, flush=True)
    time.sleep(0.05)
