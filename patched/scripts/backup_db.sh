#!/usr/bin/env bash
set -euo pipefail
cd /var/www/control-panel/backend
source ../venv/bin/activate
python manage.py create_db_backup
