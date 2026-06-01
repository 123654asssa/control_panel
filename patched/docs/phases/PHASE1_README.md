# Control Panel — Phase 1 Skeleton

Bu ZIP **Control Panel** zavod xomashyo/ombor/pul/nasiya nazorat tizimining 1-bosqich poydevori.

## Phase 1 ichida nimalar bor

- Django project skeleti
- PostgreSQL/Redis/.env tayyor konfiguratsiya
- Custom industrial premium login/dashboard dizayn poydevori
- User/Role/Permission/Employee/TelegramAccount modellari
- AuditLog modeli va middleware
- Tizim sozlamalari modeli, katta summa limitlari
- Backup log modeli va manual backup command skeleti
- aiogram Telegram bot skeleti
- systemd service namunalar
- Nginx config namunasi
- install.sh / rollback.sh / quick_check.sh

## Muhim

Bu phase real ishlab chiqarish tizimining poydevori. Xomashyo, pul, nasiya modullari keyingi phase'larda qo‘shiladi. Lekin struktura boshidan shularni ko‘taradigan qilib tayyorlangan.

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase1_skeleton.zip -d control_panel_phase1
cd control_panel_phase1
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Test

```bash
cd /var/www/control-panel/backend
source ../venv/bin/activate
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

## Keyingi phase

Phase 2: Telegram ID ruxsat tizimi + bot `/start` to‘liq workflow + role-based buttonlar.
