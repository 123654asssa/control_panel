# Control Panel — Phase 10

## Maqsad
Phase 10 dashboard va hisobotlarni uzoq muddatli ishlashga tayyorlaydi:

- Excel/PDF export joblari
- Fon rejimida export tayyorlash
- Daily summary
- Monthly summary
- Warehouse snapshot
- Debt snapshot
- Dashboard cache
- 1 yillik ma’lumotda sahifa qotib qolmasligi uchun asos

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase10_exports_snapshots_performance_patch.zip -d phase10
cd phase10
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Tekshirish

```bash
sudo ./quick_check.sh /var/www/control-panel
```

## Worker komandalar

Export joblarni tayyorlash:

```bash
/var/www/control-panel/scripts/process_report_exports.sh /var/www/control-panel
```

Summary va snapshotlarni yangilash:

```bash
/var/www/control-panel/scripts/refresh_report_snapshots.sh /var/www/control-panel
```

## Web URLlar

- `/reports/`
- `/reports/export/`
- `/reports/employees/`
- `/reports/warehouse/`
- `/reports/finance/`
- `/reports/debts/`
- `/reports/sales/`

## Eslatma
Hozir exportni qo‘lda worker komanda orqali tayyorlash mumkin. Keyingi bosqichda scheduler/systemd timer orqali avtomatik ishga tushirish va backup monitoring bilan bog‘laymiz.
