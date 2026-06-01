#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${APP_DIR:-/var/www/control-panel}"
[[ $EUID -eq 0 ]] || { echo "Root bilan ishga tushiring" >&2; exit 1; }
cp "$APP_DIR/deploy/systemd/control-panel-web.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-bot.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-worker.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-backup-daily.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-backup-daily.timer" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-healthcheck.service" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-healthcheck.timer" /etc/systemd/system/
cp "$APP_DIR/deploy/systemd/control-panel-scheduler.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now control-panel-web.service
systemctl enable --now control-panel-bot.service
systemctl enable --now control-panel-backup-daily.timer
systemctl enable --now control-panel-healthcheck.timer
systemctl status control-panel-web.service --no-pager || true
systemctl status control-panel-bot.service --no-pager || true
