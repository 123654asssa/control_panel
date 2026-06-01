#!/usr/bin/env bash
set -euo pipefail
BASE="${1:-/var/www/control-panel}"
cd "$BASE/backend"
source "$BASE/venv/bin/activate"
python manage.py phase10_process_exports --limit 10
