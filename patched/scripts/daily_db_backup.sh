#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-/var/www/control-panel}"
cd "$TARGET/backend"
source "$TARGET/venv/bin/activate"
python manage.py phase11_daily_db_backup >> "$TARGET/logs/backup.log" 2>&1
