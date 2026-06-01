# Control Panel — Windows demo ishga tushirish

Bu paket Phase 1–14 birlashtirilgan final all-in-one demo.
Windowsda SQLite ishlaydi, PostgreSQL shart emas.

## 1. Setup

ZIPni masalan `C:\control-panel` ichiga extract qiling.
Keyin ikki marta bosing:

```cmd
setup_windows.bat
```

## 2. Admin yaratish

```cmd
create_admin_windows.bat
```

## 3. Demo ma'lumot solish

```cmd
seed_demo_windows.bat
```

Demo login odatda:

```text
admin / <seed_boss_demo chiqargan random parol>
```

## 4. Webni ishga tushirish

```cmd
run_web_windows.bat
```

Brauzer:

```text
http://127.0.0.1:8000
```

## 5. Botni ishga tushirish

`backend\.env` ichida `TELEGRAM_BOT_TOKEN=` ni to‘ldiring.
Keyin:

```cmd
run_bot_windows.bat
```

## Boshliqqa ko‘rsatish URLlari

```text
/
/reports/
/stock/entries/
/warehouses/balances/
/sales/
/finance/
/debts/
/approvals/
/backups/
/security/
/monitoring/
/data-quality/
```
