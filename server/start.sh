#!/bin/bash
set -e

echo "[*] CloudStream IPTV Server starting..."
echo "[*] ADB Target: ${ADB_TARGET:-redroid:5555}"

# Start uvicorn with production settings
exec uvicorn server:app \
    --host 0.0.0.0 \
    --port 8080 \
    --timeout-keep-alive 0 \
    --log-level info
