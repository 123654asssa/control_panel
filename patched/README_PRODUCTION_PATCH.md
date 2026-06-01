# Control Panel Production Patch

Bu arxivda quyidagilar tuzatildi:

- real `.env`, `db.sqlite3`, Windows `venv`, `logs`, `staticfiles`, `__pycache__` deploy paketdan olib tashlandi;
- Django dependency `5.2 LTS` branchga moslandi;
- production `.env.production.example` qo'shildi;
- role/permission middleware, decorator va permission-aware sidebar qo'shildi;
- approve/reject/delete/export kabi amallar `POST + CSRF` bilan cheklab qo'yildi;
- production security defaultlari kuchaytirildi;
- 2FA kodi production rejimida sahifada ko'rsatilmaydigan qilindi;
- upload validation kengaytirildi va content-type tekshiruvi qo'shildi;
- systemd, nginx va installer productionga yaqin holatga keltirildi;
- backup timer service qo'shildi.

## Ishga tushirish tartibi

1. Serverda PostgreSQL DB/user yarating.
2. Fayllarni `/var/www/control-panel` ga joylang yoki `sudo bash install_ubuntu.sh` ishlating.
3. `backend/.env.production.example` ni `backend/.env` qilib nusxalang va real qiymatlarni kiriting.
4. `python manage.py migrate`, `collectstatic`, `createsuperuser` bajaring.
5. `seed_phase2`, `seed_phase3`, `phase12_seed_security`, `phase14_seed_data_quality` ni kerak bo'lsa ishga tushiring.
6. `systemctl status control-panel-web control-panel-bot` bilan tekshiring.
7. `certbot --nginx -d domain.uz -d www.domain.uz` bilan SSL yoqing.

## Muhim

Oldingi zip ichida Telegram token bo'lgan. BotFather orqali tokenni almashtiring. Eski tokenni productionda ishlatmang.
