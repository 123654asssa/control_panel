# Control Panel — Phase 11

Backup panel, disk joy nazorati, daily DB backup, haftalik qo‘lda full backup va retention qoidalari.

## Qo‘shildi

- `/backups/` — backup nazorati web paneli
- Qo‘lda database backup olish
- Qo‘lda to‘liq backup tayyorlash
- Backupni yuklab olish
- Faylni o‘chirish, lekin log tarixini saqlash
- Disk bo‘sh joy foizi va ogohlantirish
- To‘liq backup 7/14 kun olinmasa alert
- Daily database backup command
- Retention cleanup: daily 7 kun, manual full oxirgi 2 ta
- SHA256 checksum
- systemd timer namunasi

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase11_backup_panel_retention_patch.zip -d phase11
cd phase11
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Tekshirish

```bash
sudo ./quick_check.sh /var/www/control-panel
```

## Qo‘lda komandalar

```bash
/var/www/control-panel/scripts/daily_db_backup.sh /var/www/control-panel
/var/www/control-panel/scripts/manual_full_backup.sh /var/www/control-panel
/var/www/control-panel/scripts/backup_status.sh /var/www/control-panel
/var/www/control-panel/scripts/cleanup_backups.sh /var/www/control-panel
```

## Avtomatik daily backup timer

Agar xohlasangiz:

```bash
sudo cp deploy/systemd/control-panel-backup-daily.service /etc/systemd/system/
sudo cp deploy/systemd/control-panel-backup-daily.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now control-panel-backup-daily.timer
systemctl list-timers | grep control-panel
```

## Muhim tavsiya

To‘liq backupni haftada bir marta web paneldan yuklab olib, serverdan tashqarida saqlang. Serverning o‘zida qolgan backup server buzilganda yetarli himoya bermaydi.
