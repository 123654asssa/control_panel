#!/usr/bin/env bash
set -euo pipefail
BASE="${1:-/var/www/control-panel}"
cd "$BASE/backend"
source "$BASE/venv/bin/activate"
python manage.py phase10_refresh_snapshots --days 2 --snapshots
