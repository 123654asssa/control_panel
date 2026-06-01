# Control Panel — Phase 9 Dashboard & Reports Patch

Bu patch Phase 1–8 ustiga qo‘yiladi.

## Qo‘shilganlar

- Rahbar dashboardi kuchaytirildi: bugun/kecha/hafta/oy/chorak/yil/sana oralig‘i.
- `/reports/` — umumiy hisobotlar markazi.
- `/reports/employees/` — xodim mas’uliyati: pul oldi, pul berdi, zimmasida, savdo, nasiya, xomashyo.
- `/reports/warehouse/` — ledger asosida ombor qoldig‘i.
- `/reports/finance/` — pul kirim/chiqim.
- `/reports/debts/` — bizning qarzimiz / bizga qarzlar / muddati o‘tganlar.
- `/reports/sales/` — naqd, qisman va nasiya savdolar.
- `/reports/approvals/` — tasdiqlash kutilayotganlar, katta summa nazorati.
- `ReportExportJob` modeli — katta Excel/PDF hisobotlarni keyingi bosqichda background export qilish uchun navbat yadrosi.
- Bot uchun `bot/services/report_service.py` qisqa hisobot servisi.

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase9_dashboard_reports_patch.zip -d phase9
cd phase9
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Tekshirish

```bash
sudo ./quick_check.sh /var/www/control-panel
```

Web URLlar:

- `/`
- `/reports/`
- `/reports/employees/`
- `/reports/warehouse/`
- `/reports/finance/`
- `/reports/debts/`
- `/reports/sales/`
- `/reports/approvals/`

## Keyingi bosqich

Phase 10: Excel/PDF export worker, daily/monthly summary snapshot, dashboard performance caching.
