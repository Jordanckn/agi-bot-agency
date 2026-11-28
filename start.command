#!/bin/sh
cd "$(dirname "$0")" || exit 1
PORT="${AGIBOT_PORT:-8788}"
(sleep 1; open "http://127.0.0.1:$PORT" 2>/dev/null || xdg-open "http://127.0.0.1:$PORT") &
exec python3 server.py
