# Control Panel — Phase 6

Bu patch Phase 1–5 ustiga qo‘yiladi va pul/savdo/nasiya yadrosini qo‘shadi.

## Qo‘shilgan modullar

- `partners` — mijoz/yetkazib beruvchilar yagona katalogi
- `sales` — naqd, qisman va nasiya savdo
- `finance` — pul oldim / pul berdim / savdo puli / qarz to‘lovi
- `debts` — bizning qarzimiz va bizga qarzlar
- Bot formalar: `Pul oldim`, `Pul berdim`, `Savdo`, `Nasiya savdo`
- Stock kirim tasdiqlanganda: to‘langan qismi pul chiqimga, qolgani `bizning qarzimiz`ga yoziladi
- Savdo tasdiqlanganda: ombor ledger kamayadi, olingan pul financega, qolgan nasiya `bizga qarz`ga yoziladi
- Katta summa qoidasi saqlanadi: `25 000 USD` yoki `250 000 000 UZS`dan yuqori operatsiyada hujjat majburiy

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase6_finance_sales_debts_patch.zip -d phase6
cd phase6
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
sudo ./quick_check.sh /var/www/control-panel
```

## Tekshirish URLlari

- `/partners/`
- `/sales/`
- `/finance/`
- `/debts/`
- `/debts/overdue/`

## Muhim

Tasdiqlanmagan savdo/pul/qarz yozuvi yakuniy hisobga kirmaydi. Ombor, pul va qarz faqat tasdiqdan keyin transaction ichida yangilanadi.
