# Control Panel — Phase 5

Phase 5 patch: hujjat/rasm/chek/nakladnoy biriktirish moduli va katta summa tasdiqlash gate.

## Qo‘shildi
- `apps.documents` — generic Attachment modeli
- Webda kirim/chiqim tafsilotida hujjat yuklash paneli
- Hujjatlar arxivi: `/documents/`
- JPG, PNG, WEBP, PDF ruxsat; maksimal 15 MB
- Fayl o‘chirish soft-delete + audit log
- Katta summa kirimida hujjat bo‘lmaguncha tasdiqlash bloklanadi
- Audit: upload/download/delete yoziladi

## Katta summa qoidasi
- 25 000 USD yoki 250 000 000 UZS dan oshsa hujjat majburiy.
- Hujjat biriktirilmaguncha kirim approved bo‘lmaydi.

## O‘rnatish
```bash
unzip control_panel_phase5_documents_high_value_patch.zip -d phase5
cd phase5
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```
