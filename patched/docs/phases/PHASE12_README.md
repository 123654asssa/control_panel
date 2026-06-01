# Control Panel — Phase 12 Security Hardening

Bu patch Phase 1–11 ustiga qo‘yiladi. Asosiy urg‘u: **xavfsizlik, login bloklash, sessiya nazorati, noma’lum Telegram ID alertlari va 2FA boshlang‘ich modeli**.

## Qo‘shildi

- `/security/` — Xavfsizlik markazi
- `SecurityEvent` — muhim xavfsizlik hodisalari
- `LoginAttempt` — login urinishlari tarixi
- `UserTwoFactor` — 2FA boshlang‘ich modeli
- Login noto‘g‘ri kiritilsa hisoblash
- 5 marta xato paroldan keyin 15 daqiqaga bloklash
- Web sessiya idle timeout: 120 daqiqa
- Session/security headers
- Noma’lum Telegram ID botga yozsa critical security event
- Bloklangan xodim botdan urinib ko‘rsa warning event
- `/security/` sahifasida critical/warning/failed login/unknown Telegram ko‘rsatkichlari
- `phase12_security_status` komandasi

## O‘rnatish

```bash
cd /home/mirolim/upload
unzip control_panel_phase12_security_hardening_patch.zip -d phase12
cd phase12

chmod +x install.sh rollback.sh quick_check.sh
sudo ./install.sh /var/www/control-panel
```

## Tekshirish

```bash
sudo ./quick_check.sh /var/www/control-panel
sudo systemctl restart control-panel-web
sudo systemctl restart control-panel-bot
```

Web:

```text
/security/
```

Status:

```bash
/var/www/control-panel/scripts/security_status.sh /var/www/control-panel
```

## Muhim sozlamalar `.env`

```env
SECURITY_LOGIN_MAX_FAILED_ATTEMPTS=5
SECURITY_LOGIN_LOCK_MINUTES=15
SECURITY_IDLE_TIMEOUT_MINUTES=120
SECURITY_SUPERADMIN_2FA_REQUIRED=false
SECURITY_2FA_CODE_TTL_MINUTES=5
SESSION_COOKIE_AGE=7200
SESSION_EXPIRE_AT_BROWSER_CLOSE=true
```

## Eslatma

2FA Phase 12 da boshlang‘ich model sifatida qo‘shildi. `SECURITY_SUPERADMIN_2FA_REQUIRED=false` turadi, chunki real Telegram orqali kod yuborish keyingi phase’da to‘liq ulanadi. Shuning uchun loginni buzib qo‘ymaslik uchun majburiy 2FA default o‘chirilgan.
