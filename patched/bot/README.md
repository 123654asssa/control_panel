# Control Panel Telegram Bot — Phase 2

Ishlaydigan qismlar:

- `/start` Telegram ID bo‘yicha ruxsat tekshiradi.
- Ruxsat yo‘q bo‘lsa, IDni chiqarib beradi va audit logga yozadi.
- Ruxsat bor bo‘lsa, xodim roli bo‘yicha buttonlar chiqadi.
- Har bir button bosilishi audit logga yoziladi.
- Hozir operatsiya formalari placeholder; keyingi phaselarda xomashyo/pul/nasiya formalari ulanadi.

Ishga tushirish:

```bash
cd /var/www/control-panel/bot
source ../venv/bin/activate
python main.py
```
