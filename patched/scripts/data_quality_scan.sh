#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-/var/www/control-panel}"
cd "$TARGET/backend"
source "$TARGET/venv/bin/activate"
python manage.py phase14_scan_data_quality
python manage.py phase14_data_quality_status
