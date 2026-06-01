# Control Panel — Phase 4

Bu patch Phase 1–3 ustiga qo‘yiladi.

## Qo‘shilganlar

- Telegram bot orqali `Xomashyo kirim` bosqichma-bosqich kiritish
- Telegram bot orqali `Xomashyo chiqim` bosqichma-bosqich kiritish
- Ombor qoldig‘ini botdan ko‘rish
- Bugungi xodim hisobotlarini botdan ko‘rish
- Ruxsat, xodim statusi va role buttonlar saqlanadi
- Kirim/chiqim `pending` statusda yaratiladi
- Ombor ledger faqat webda boshliq/admin tasdiqlagandan keyin o‘zgaradi
- Katta summa: 25 000 USD yoki 250 000 000 so‘mdan yuqori bo‘lsa `is_high_value=True`
- Katta summa bo‘lsa hujjat raqami va izoh majburiy qilindi
- Botda dubl submitdan himoya: confirmdan keyin state tozalanadi
- StockEntry/StockOutput raqami yaratish kuchaytirildi

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase4_bot_stock_forms_patch.zip -d phase4
cd phase4
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
sudo ./quick_check.sh /var/www/control-panel
```

## Test

1. Webda xodimga Telegram ID va `stock_entry`, `stock_output`, `warehouse_balance` buttonlari berilganini tekshiring.
2. Botda `/start` bosing.
3. `🌾 Xomashyo kirim` bosib, forma to‘ldiring.
4. Webda `/stock/entries/?status=pending` orqali pending kirimni ko‘ring.
5. Webda tasdiqlangandan keyin ombor ledger yangilanadi.

## Muhim eslatma

Phase 4 media fayl/rasm saqlashni hali ulmaydi. Katta summa bo‘lsa vaqtincha hujjat raqami va izoh majburiy. Rasm/chek/nakladnoy fayl saqlash Phase 5/6 da alohida `files` moduli bilan ulanadi.
