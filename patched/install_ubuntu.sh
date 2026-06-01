#!/usr/bin/env bash
# ============================================================
# Control Panel — Ubuntu/Debian installer
# Usage:  sudo bash install_ubuntu.sh
# ============================================================
set -Eeuo pipefail

APP_DIR="${APP_DIR:-/var/www/control-panel}"
APP_USER="${APP_USER:-www-data}"
APP_GROUP="${APP_GROUP:-www-data}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log()  { echo -e "\033[1;32m[control-panel]\033[0m $*"; }
warn() { echo -e "\033[1;33m[control-panel WARN]\033[0m $*"; }
fail() { echo -e "\033[1;31m[control-panel ERROR]\033[0m $*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || fail "Skriptni root bilan ishga tushiring: sudo bash install_ubuntu.sh"

# ── Step 1: system packages ──────────────────────────────────
log "1/8  Tizim paketlari o'rnatilmoqda..."
apt-get update -qq
apt-get install -y --no-install-recommends \
    python3 python3-venv python3-pip python3-dev \
    build-essential libpq-dev \
    postgresql postgresql-contrib \
    redis-server \
    nginx \
    rsync curl git \
    certbot python3-certbot-nginx 2>&1 | tail -5

# ── Step 2: copy project files ───────────────────────────────
log "2/8  Loyiha fayllari $APP_DIR ga ko'chirilmoqda..."
mkdir -p "$APP_DIR"
if [[ "$(readlink -f "$SRC_DIR")" != "$(readlink -f "$APP_DIR")" ]]; then
    rsync -a --delete \
        --exclude 'venv/' \
        --exclude '.venv/' \
        --exclude 'backend/.env' \
        --exclude 'backend/db.sqlite3' \
        --exclude 'logs/' \
        --exclude 'backups/' \
        --exclude 'staticfiles/' \
        --exclude '__pycache__/' \
        --exclude '*.pyc' \
        --exclude '.git/' \
        "$SRC_DIR/" "$APP_DIR/"
else
    log "SRC_DIR va APP_DIR bir xil. Fayl ko'chirish o'tkazib yuborildi."
fi

# ── Step 3: create required dirs ────────────────────────────
mkdir -p \
    "$APP_DIR/logs" \
    "$APP_DIR/backups" \
    "$APP_DIR/staticfiles" \
    "$APP_DIR/backend/media"
find "$APP_DIR/scripts" -name '*.sh' -exec chmod +x {} \; 2>/dev/null || true
find "$APP_DIR" -maxdepth 1 -name '*.sh' -exec chmod +x {} \; 2>/dev/null || true

# ── Step 4: .env setup ───────────────────────────────────────
log "3/8  .env konfiguratsiyasi tekshirilmoqda..."
ENV_FILE="$APP_DIR/backend/.env"
EXAMPLE_FILE="$APP_DIR/backend/.env.production.example"

if [[ ! -f "$ENV_FILE" ]]; then
    [[ -f "$EXAMPLE_FILE" ]] || fail ".env.production.example fayli topilmadi: $EXAMPLE_FILE"
    cp "$EXAMPLE_FILE" "$ENV_FILE"
    chown "$APP_USER:$APP_GROUP" "$ENV_FILE"
    chmod 640 "$ENV_FILE"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    warn "  backend/.env yaratildi. Uni to'ldiring va skriptni qayta ishga tushiring:"
    echo "  sudo nano $ENV_FILE"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    fail "  To'ldirgandan so'ng: sudo bash $SRC_DIR/install_ubuntu.sh"
fi

# Guard against unconfigured secrets
if grep -Eiq 'CHANGE_ME|unsafe-dev-key|dev-only-change' "$ENV_FILE"; then
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    fail "$ENV_FILE ichida CHANGE_ME/default qiymatlar bor. Avval production qiymatlarini kiriting:\n  sudo nano $ENV_FILE"
fi

chown "$APP_USER:$APP_GROUP" "$ENV_FILE"
chmod 640 "$ENV_FILE"
chown -R "$APP_USER:$APP_GROUP" "$APP_DIR"

# ── Step 5: Python venv + requirements ──────────────────────
log "4/8  Python virtual muhit tayyorlanmoqda..."
VENV="$APP_DIR/venv"
sudo -u "$APP_USER" python3 -m venv "$VENV"
sudo -u "$APP_USER" "$VENV/bin/pip" install --upgrade pip wheel setuptools --quiet
sudo -u "$APP_USER" "$VENV/bin/pip" install -r "$APP_DIR/backend/requirements.txt" --quiet
log "      requirements.txt o'rnatildi."

# ── Step 6: Django checks + migrate + collectstatic ─────────
log "5/8  Django tekshiruv, migrate, collectstatic..."
cd "$APP_DIR/backend"
sudo -u "$APP_USER" "$VENV/bin/python" manage.py check --deploy 2>&1 || warn "manage.py check --deploy ogohlantirish berdi. Tekshiring."
sudo -u "$APP_USER" "$VENV/bin/python" manage.py migrate --noinput
sudo -u "$APP_USER" "$VENV/bin/python" manage.py collectstatic --noinput --clear

# ── Step 7: systemd services ─────────────────────────────────
log "6/8  Systemd service fayllari o'rnatilmoqda..."
SYSTEMD_SRC="$APP_DIR/deploy/systemd"
for svc in \
    control-panel-web.service \
    control-panel-bot.service \
    control-panel-backup-daily.service \
    control-panel-backup-daily.timer \
    control-panel-healthcheck.service \
    control-panel-healthcheck.timer; do
    if [[ -f "$SYSTEMD_SRC/$svc" ]]; then
        cp "$SYSTEMD_SRC/$svc" "/etc/systemd/system/$svc"
        log "      Copied: $svc"
    else
        warn "      Not found: $SYSTEMD_SRC/$svc — o'tkazib yuborildi."
    fi
done

systemctl daemon-reload
systemctl enable --now control-panel-web.service
systemctl enable --now control-panel-bot.service
systemctl enable --now control-panel-backup-daily.timer
systemctl enable --now control-panel-healthcheck.timer

# ── Step 8: Nginx config ─────────────────────────────────────
log "7/8  Nginx konfiguratsiya..."
NGINX_CONF="$APP_DIR/deploy/nginx/control-panel.conf"
if [[ -f "$NGINX_CONF" ]]; then
    cp "$NGINX_CONF" /etc/nginx/sites-available/control-panel
    ln -sf /etc/nginx/sites-available/control-panel /etc/nginx/sites-enabled/control-panel
    # Remove default site to avoid conflicts
    rm -f /etc/nginx/sites-enabled/default
    nginx -t && systemctl reload nginx
    log "      Nginx qayta yuklandi."
else
    warn "      Nginx config topilmadi: $NGINX_CONF"
fi

log "8/8  O'rnatish tugadi."
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✓  Keyingi qadamlar:"
echo ""
echo "  1. Domain nomini nginx configga yozing:"
echo "     sudo nano /etc/nginx/sites-available/control-panel"
echo ""
echo "  2. Superuser yarating:"
echo "     cd $APP_DIR/backend"
echo "     sudo -u $APP_USER $VENV/bin/python manage.py createsuperuser"
echo ""
echo "  3. SSL sertifikati (Certbot):"
echo "     sudo certbot --nginx -d your-domain.uz -d www.your-domain.uz"
echo ""
echo "  4. Servislar holatini tekshiring:"
echo "     sudo bash $APP_DIR/quick_check_ubuntu.sh"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
