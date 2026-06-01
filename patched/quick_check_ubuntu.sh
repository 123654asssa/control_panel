#!/usr/bin/env bash
# ============================================================
# Control Panel — quick status check
# Usage: sudo bash quick_check_ubuntu.sh
# ============================================================
set -euo pipefail
APP_DIR="${APP_DIR:-/var/www/control-panel}"
VENV="$APP_DIR/venv"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Control Panel — Tizim holati"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Services
for svc in control-panel-web control-panel-bot nginx postgresql redis-server; do
    STATUS=$(systemctl is-active "$svc" 2>/dev/null || echo "not-found")
    if [[ "$STATUS" == "active" ]]; then
        echo "  ✓  $svc: $STATUS"
    else
        echo "  ✗  $svc: $STATUS"
    fi
done

echo ""
echo "── Timers ──────────────────────────────────────────────────"
for t in control-panel-backup-daily.timer control-panel-healthcheck.timer; do
    STATUS=$(systemctl is-active "$t" 2>/dev/null || echo "not-found")
    echo "  $t: $STATUS"
done

echo ""
echo "── Django checks ───────────────────────────────────────────"
cd "$APP_DIR/backend"
"$VENV/bin/python" manage.py check 2>&1 || echo "  [!] manage.py check xato berdi"
"$VENV/bin/python" manage.py showmigrations 2>&1 | grep -E '\[X\]|\[ \]' | tail -30

echo ""
echo "── HTTP health ─────────────────────────────────────────────"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 http://127.0.0.1:8100/ || echo "ERR")
if [[ "$HTTP_CODE" == "200" || "$HTTP_CODE" == "302" ]]; then
    echo "  ✓  Gunicorn HTTP: $HTTP_CODE"
else
    echo "  ✗  Gunicorn HTTP: $HTTP_CODE (boshlanmagan yoki xato)"
fi

echo ""
echo "── Disk ────────────────────────────────────────────────────"
df -h "$APP_DIR" | tail -1

echo ""
echo "── Logs (oxirgi 8 qator) ───────────────────────────────────"
journalctl -u control-panel-web --no-pager -n 8 --output=short 2>/dev/null || true

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Log ko'rish komandalar:"
echo "  journalctl -u control-panel-web -f"
echo "  journalctl -u control-panel-bot -f"
echo "  journalctl -u control-panel-backup-daily -n 40"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
