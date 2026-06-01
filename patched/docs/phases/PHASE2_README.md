# Control Panel — Phase 2 Bot Access Patch

Bu patch Phase 1 ustiga qo‘yiladi.

Qo‘shilganlar:

- Telegram ID ruxsat tekshiruvi
- Xodim roli bo‘yicha bot buttonlari
- Webda xodim qo‘shish/tahrirlash
- Webda Telegram ID biriktirish
- Bot buttonlari matrix sahifasi
- `seed_phase2` management command
- Bot `/start` real ruxsat tekshiruvi bilan
- Ruxsatsiz Telegram urinishlari audit logga yoziladi

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase2_bot_permissions_patch.zip -d phase2
cd phase2
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Seed command

Install script o‘zi ishga tushiradi. Qo‘lda:

```bash
cd /var/www/control-panel/backend
source ../venv/bin/activate
python manage.py seed_phase2
```

## Botni tekshirish

1. Webga kiring.
2. Xodim qo‘shing.
3. Rol tanlang.
4. Telegram ID biriktiring.
5. Bot service’ni restart qiling:

```bash
sudo systemctl restart control-panel-bot
sudo journalctl -u control-panel-bot -n 80 --no-pager
```

Yoki qo‘lda:

```bash
cd /var/www/control-panel/bot
source ../venv/bin/activate
python main.py
```

Botda `/start` bosing.
