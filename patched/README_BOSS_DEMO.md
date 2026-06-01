# Boshliqqa ko‘rsatish tartibi

1. Login qiling.
2. Dashboard oching: `/`
3. Xomashyo kirim: `/stock/entries/`
4. Ombor qoldig‘i: `/warehouses/balances/`
5. Savdo/nasiya: `/sales/`
6. Pul: `/finance/`
7. Qarzdorlik: `/debts/`
8. Tasdiqlashlar: `/approvals/`
9. Hisobotlar: `/reports/`
10. Xavfsizlik: `/security/`
11. Monitoring: `/monitoring/`
12. Data Quality: `/data-quality/`

Demo seed ishlatilsa login:

```text
admin / <seed_boss_demo chiqargan random parol>
```

Boshliqqa aytiladigan asosiy g‘oya:

- Xodimlar faqat Telegram bot orqali hisobot kiritadi.
- Webga faqat rahbar/admin kiradi.
- Tasdiqlanmaguncha ombor/pul/qarz yakuniy hisobga kirmaydi.
- 25 000 USD yoki 250 000 000 so‘mdan katta operatsiyada hujjat majburiy.
- Tasdiqlangan yozuv to‘g‘ridan-to‘g‘ri o‘zgarmaydi; correction orqali tarix bilan yuradi.
- Backup, monitoring, audit va data quality markazlari bor.
