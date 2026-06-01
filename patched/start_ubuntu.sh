#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/backend"
source "$ROOT/venv/bin/activate"
echo "Opening: http://SERVER_IP:8000"
python manage.py runserver 0.0.0.0:8000
