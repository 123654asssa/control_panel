# Control Panel Phase 14 — Data Quality Smart Core

Bu patch mahsulot/hamkor nomlari dubl bo‘lib ketmasligi, katta-kichik harf, o‘zbek/ruscha yozuv, apostrof, qisqartma va aliaslar sabab ombor/pul/nasiya hisobi buzilmasligi uchun qo‘shildi.

## Qo‘shilganlar

- `/data-quality/` — Data Quality markazi
- `/data-quality/duplicates/` — mahsulot/hamkor dubl nomzodlari
- `/data-quality/warnings/` — narx, miqdor, hujjat va validatsiya ogohlantirishlari
- `/data-quality/rules/` — smart validation qoidalari
- kuchaytirilgan normalizatsiya:
  - `Bug‘doy`, `bugdoy`, `BUGDOY`, `Бугдой`, `Пшеница` kabi yozuvlar bir xil tekshiriladi
  - `Ali Agro`, `ali-agro`, `Али Агро`, `MCHJ Ali Agro` kabi hamkorlar o‘xshash tekshiriladi
- telefon/INN bo‘yicha hamkor dubl tekshiruvi
- mahsulot narxi/miqdori uchun smart warning yadrosi
- bot uchun `bot/services/data_quality_service.py` helperi
- `phase14_scan_data_quality` va `phase14_data_quality_status` komandalar

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase14_data_quality_smart_core_patch.zip -d phase14
cd phase14
chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Tekshirish

```bash
sudo ./quick_check.sh /var/www/control-panel
/var/www/control-panel/scripts/data_quality_scan.sh /var/www/control-panel
```

Web sahifalar:

```text
/data-quality/
/data-quality/duplicates/
/data-quality/warnings/
/data-quality/rules/
```

## Muhim

Bu phase dubl/alias va warning yadro qismini qo‘shadi. Keyingi phase’da bu smart tekshiruvlar botdagi kirim/chiqim/savdo/pul formalarining ichiga chuqurroq ulanadi.
