# Control Panel — Ubuntu/Linux Production Deploy

Bu paket Linux serverga joylash uchun tozalangan va productionga yaqinlashtirilgan:
`.env`, `db.sqlite3`, Windows `venv`, `logs`, `staticfiles`, `backups` paketdan chiqarilgan.

## 1) ZIPni serverga yuklash va ochish

```bash
sudo mkdir -p /opt/control-panel-source
cd /opt/control-panel-source
sudo unzip control-panel-production-patched.zip
cd control-panel
```

## 2) PostgreSQL tayyorlash

```bash
sudo ./prepare_postgres_ubuntu.sh control_panel_db control_panel_user 'JUDA_KUCHLI_PAROL'
```

Yoki qo'lda:

```bash
sudo -u postgres psql
```

```sql
CREATE USER control_panel_user WITH PASSWORD 'JUDA_KUCHLI_PAROL';
CREATE DATABASE control_panel_db OWNER control_panel_user;
ALTER ROLE control_panel_user SET client_encoding TO 'utf8';
ALTER ROLE control_panel_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE control_panel_user SET timezone TO 'Asia/Tashkent';
\q
```

## 3) Birinchi install

```bash
sudo bash install_ubuntu.sh
```

Skript birinchi ishga tushganda `/var/www/control-panel/backend/.env` yaratadi va to'ldirishni so'raydi.

```bash
sudo nano /var/www/control-panel/backend/.env
```

Majburiy o'zgartiriladigan qiymatlar:

```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=UZUN_RANDOM_SECRET_KEY
DJANGO_ALLOWED_HOSTS=domain.uz,www.domain.uz,SERVER_IP
DJANGO_CSRF_TRUSTED_ORIGINS=https://domain.uz,https://www.domain.uz
DB_ENGINE=postgres
POSTGRES_DB=control_panel_db
POSTGRES_USER=control_panel_user
POSTGRES_PASSWORD=JUDA_KUCHLI_PAROL
TELEGRAM_BOT_TOKEN=YANGI_BOT_TOKEN
WEB_PANEL_URL=https://domain.uz
```

Eski zip ichiga token tushib qolgan bo'lsa, BotFather orqali tokenni yangilang.

## 4) Installni qayta ishga tushirish

`.env` to'ldirilgandan keyin:

```bash
sudo bash install_ubuntu.sh
```

Skript quyidagilarni qiladi:

- Python venv yaratadi;
- requirements o'rnatadi;
- `manage.py check`, `migrate`, `collectstatic` bajaradi;
- systemd service/timerlarni o'rnatadi;
- nginx configni ulaydi.

## 5) Superuser yaratish

```bash
cd /var/www/control-panel/backend
sudo -u www-data ../venv/bin/python manage.py createsuperuser
```

Role/permission seed kerak bo'lsa:

```bash
sudo -u www-data ../venv/bin/python manage.py seed_phase2
sudo -u www-data ../venv/bin/python manage.py seed_phase3
sudo -u www-data ../venv/bin/python manage.py phase12_seed_security
sudo -u www-data ../venv/bin/python manage.py phase14_seed_data_quality
```

## 6) Service holatini tekshirish

```bash
sudo systemctl status control-panel-web --no-pager
sudo systemctl status control-panel-bot --no-pager
sudo systemctl status control-panel-backup-daily.timer --no-pager
sudo systemctl status control-panel-healthcheck.timer --no-pager
sudo journalctl -u control-panel-web -n 100 --no-pager
```

## 7) Nginx va SSL

Nginxda domainni o'zgartiring:

```bash
sudo nano /etc/nginx/sites-available/control-panel
sudo nginx -t
sudo systemctl reload nginx
```

SSL:

```bash
sudo certbot --nginx -d domain.uz -d www.domain.uz
```

## 8) Quick check

```bash
sudo bash /var/www/control-panel/quick_check_ubuntu.sh
```

## Muhim eslatma

Demo seed/parollarni productionda ishlatmang. Productionda faqat yangi superuser va kuchli parollar bilan boshlang.
