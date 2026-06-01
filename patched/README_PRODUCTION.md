# Control Panel — Production Deployment Guide

> Django 5.2 · PostgreSQL · Gunicorn · Nginx · systemd · Telegram Bot (aiogram 3)  
> Design: Dark Navy Sidebar + Light Content + Emerald/Green Accent

---

## Table of Contents

1. [Requirements](#1-requirements)
2. [First-time Ubuntu Install](#2-first-time-ubuntu-install)
3. [PostgreSQL Setup](#3-postgresql-setup)
4. [Configure .env](#4-configure-env)
5. [Run the Installer](#5-run-the-installer)
6. [Create Superuser](#6-create-superuser)
7. [SSL with Certbot](#7-ssl-with-certbot)
8. [Check Service Status](#8-check-service-status)
9. [View Logs](#9-view-logs)
10. [Backup & Restore](#10-backup--restore)
11. [Update / Redeploy](#11-update--redeploy)
12. [Security Checklist](#12-security-checklist)
13. [Remaining Manual Steps](#13-remaining-manual-steps)

---

## 1. Requirements

| Component     | Minimum           |
|---------------|-------------------|
| OS            | Ubuntu 22.04 LTS or 24.04 LTS |
| Python        | 3.11+             |
| PostgreSQL    | 14+               |
| Nginx         | 1.18+             |
| Redis         | 6+ (for Telegram bot FSM) |
| RAM           | 1 GB minimum, 2 GB recommended |
| Disk          | 10 GB minimum     |

---

## 2. First-time Ubuntu Install

```bash
# 1. Upload the project ZIP to the server
scp control-panel-FINAL-patched.zip user@YOUR_SERVER:/tmp/

# 2. Extract
cd /tmp
unzip control-panel-FINAL-patched.zip
cd patched

# 3. Run installer (as root)
sudo bash install_ubuntu.sh
```

The installer will:
- Install system packages (Python, PostgreSQL, Redis, Nginx, Certbot)
- Copy project files to `/var/www/control-panel/`
- Stop if `.env` has unconfigured CHANGE_ME values
- Create Python venv and install requirements
- Run `manage.py migrate`
- Run `manage.py collectstatic`
- Install and enable all systemd services
- Configure Nginx

---

## 3. PostgreSQL Setup

```bash
# Create database and user (run as root, BEFORE the main installer)
sudo bash prepare_postgres_ubuntu.sh control_panel_db control_panel_user 'YourStrongPassword'
```

This script is idempotent — safe to run multiple times.

---

## 4. Configure .env

```bash
# Copy the template
sudo cp /var/www/control-panel/backend/.env.production.example /var/www/control-panel/backend/.env
sudo nano /var/www/control-panel/backend/.env
```

**Mandatory fields to change:**

| Variable | Example |
|----------|---------|
| `DJANGO_SECRET_KEY` | `python3 -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `DJANGO_ALLOWED_HOSTS` | `your-domain.uz,www.your-domain.uz` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://your-domain.uz,https://www.your-domain.uz` |
| `POSTGRES_PASSWORD` | your strong DB password |
| `TELEGRAM_BOT_TOKEN` | from @BotFather |

```bash
# Set correct permissions
sudo chown www-data:www-data /var/www/control-panel/backend/.env
sudo chmod 640 /var/www/control-panel/backend/.env
```

---

## 5. Run the Installer

```bash
sudo bash /tmp/patched/install_ubuntu.sh
```

> The installer guards against unconfigured `.env` values and will fail loudly with instructions if secrets are not set.

---

## 6. Create Superuser

```bash
cd /var/www/control-panel/backend
sudo -u www-data ../venv/bin/python manage.py createsuperuser
```

> ⚠️ **Do not use** `seed_boss_demo` in production. It creates demo users with weak passwords.

---

## 7. SSL with Certbot

```bash
# Update nginx config with your domain first
sudo nano /etc/nginx/sites-available/control-panel
# Change 'example.uz' to your real domain, then:

sudo nginx -t && sudo systemctl reload nginx

# Issue certificate
sudo certbot --nginx -d your-domain.uz -d www.your-domain.uz

# After certbot completes, update .env:
# SECURE_SSL_REDIRECT=True
# SESSION_COOKIE_SECURE=True
# CSRF_COOKIE_SECURE=True
# DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.uz

# Uncomment the HSTS header in nginx config and reload
sudo systemctl reload nginx
```

Auto-renewal is configured by Certbot. Test with:
```bash
sudo certbot renew --dry-run
```

---

## 8. Check Service Status

```bash
# Quick full status check
sudo bash /var/www/control-panel/quick_check_ubuntu.sh

# Individual services
sudo systemctl status control-panel-web
sudo systemctl status control-panel-bot
sudo systemctl status control-panel-backup-daily.timer
sudo systemctl status control-panel-healthcheck.timer

# All timers
sudo systemctl list-timers | grep control-panel
```

---

## 9. View Logs

```bash
# Web app (live tail)
sudo journalctl -u control-panel-web -f

# Telegram bot (live tail)
sudo journalctl -u control-panel-bot -f

# Last 100 lines
sudo journalctl -u control-panel-web -n 100 --no-pager

# Last backup run
sudo journalctl -u control-panel-backup-daily -n 40 --no-pager

# Nginx logs
sudo tail -f /var/log/nginx/error.log
sudo tail -f /var/log/nginx/access.log

# Django log file
sudo tail -f /var/www/control-panel/logs/django.log
```

---

## 10. Backup & Restore

**Manual backup from web panel:** Go to `/backups/` → click "Database Backup"

**Manual backup from command line:**
```bash
cd /var/www/control-panel/backend
sudo -u www-data ../venv/bin/python manage.py phase11_daily_db_backup
```

**Automatic daily backup** runs at 03:15 via systemd timer.

**Restore from backup:**
```bash
# Find backup file
ls /var/www/control-panel/backups/

# Restore PostgreSQL dump
sudo -u postgres pg_restore -d control_panel_db /var/www/control-panel/backups/BACKUP_FILE.dump
```

> ⚠️ Backups automatically exclude `.env`, tokens, and SQLite files.

---

## 11. Update / Redeploy

```bash
# 1. Upload new ZIP, extract
unzip control-panel-FINAL-patched.zip -d /tmp/new-version/

# 2. Re-run installer (idempotent)
sudo APP_DIR=/var/www/control-panel bash /tmp/new-version/patched/install_ubuntu.sh

# The installer will:
# - rsync new files (preserving .env, logs, backups, media)
# - pip install new requirements
# - run migrate
# - collectstatic
# - reload services
```

---

## 12. Security Checklist

- [ ] `DJANGO_DEBUG=False` in `.env`
- [ ] `DJANGO_SECRET_KEY` is a strong 64-char random value
- [ ] `TELEGRAM_BOT_TOKEN` is set (not empty or CHANGE_ME)
- [ ] `DJANGO_ALLOWED_HOSTS` contains only your domain/IP
- [ ] `DJANGO_CSRF_TRUSTED_ORIGINS` starts with `https://`
- [ ] `SESSION_COOKIE_SECURE=True` (after SSL)
- [ ] `CSRF_COOKIE_SECURE=True` (after SSL)
- [ ] `SECURE_SSL_REDIRECT=True` (after SSL)
- [ ] `.env` has permissions `640` and owner `www-data`
- [ ] Nginx HTTPS is configured and working
- [ ] Certbot auto-renewal is active
- [ ] No demo users exist in production
- [ ] `seed_boss_demo` has NOT been run in production
- [ ] Firewall: only ports 22, 80, 443 are open
- [ ] `ufw allow 'Nginx Full' && ufw enable`

---

## 13. Remaining Manual Steps

The following cannot be automated and require your manual action:

| # | Action | Where |
|---|--------|-------|
| 1 | Replace `example.uz` in nginx config with your real domain | `/etc/nginx/sites-available/control-panel` |
| 2 | Set `DJANGO_SECRET_KEY` in `.env` (generate a new one) | `/var/www/control-panel/backend/.env` |
| 3 | Set `POSTGRES_PASSWORD` in `.env` | same |
| 4 | Set `TELEGRAM_BOT_TOKEN` in `.env` | same |
| 5 | Set `TELEGRAM_ADMIN_IDS` with your Telegram user ID | same |
| 6 | Run `createsuperuser` | `manage.py createsuperuser` |
| 7 | Configure Certbot SSL | `certbot --nginx -d your-domain.uz` |
| 8 | Enable HSTS header in nginx (after SSL verified working) | `/etc/nginx/sites-available/control-panel` |
| 9 | Set up firewall rules | `ufw allow 'Nginx Full' && ufw enable` |
| 10 | Configure role/permission seeds | Django admin or `manage.py shell` |
| 11 | Test 2FA Telegram delivery (if `SECURITY_SUPERADMIN_2FA_REQUIRED=True`) | Telegram bot |
| 12 | Verify backup destination has enough disk space | `df -h /var/www/control-panel/backups` |
