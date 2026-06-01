#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-/var/www/control-panel}"
cd "$TARGET/backend"
source "$TARGET/venv/bin/activate"
python manage.py phase13_run_health_check
python manage.py phase13_monitoring_status
