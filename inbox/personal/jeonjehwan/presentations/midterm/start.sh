#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
echo "Open http://127.0.0.1:3030 — Ctrl+C to stop"
exec python3 -m http.server 3030 --bind 127.0.0.1

