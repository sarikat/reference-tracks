#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "localhost")
echo "Reference Tracks running at:"
echo "  Mac:   http://localhost:8000"
echo "  Phone: http://$IP:8000  (same WiFi)"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
