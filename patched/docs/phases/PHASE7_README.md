# Control Panel — Phase 7

Bu patch Phase 1–6 ustiga qo‘yiladi.

Qo‘shilgan asosiy imkoniyatlar:

- Umumiy **Tasdiqlashlar markazi**: xomashyo kirim/chiqim, savdo, pul operatsiyasi, qarz to‘lovi va correction so‘rovlari bitta joyda ko‘rinadi.
- `Approval` modeli: har bir pending operatsiya alohida approval yozuvi bilan yuradi.
- `sync_phase7_approvals` komandasi: oldingi pending yozuvlarni ham tasdiqlash markaziga yig‘adi.
- Webda tasdiqlash/rad etish: mavjud domain service’lar orqali transaction bilan ishlaydi.
- `CorrectionRequest` modeli: xodim xato kiritgan ma’lumotni to‘g‘ridan-to‘g‘ri edit qilmaydi, tuzatish so‘rovi ochadi.
- Tasdiqlangan yozuvlar lock qoidasi: approved bo‘lgan moliyaviy/ombor yozuvlar bevosita o‘zgartirilmaydi, correction audit sifatida saqlanadi.
- Audit log: approval, rejection, correction request, correction approve/reject hammasi yoziladi.

Muhim: approved ledger/pul/qarz yozuvlari bo‘yicha real miqdor/summa o‘zgarishi keyingi Phase 8 da domain-specific correction ledger orqali qilinadi. Phase 7 da asosiy maqsad — teshiksiz tasdiqlash va correction so‘rovlari markazini yaratish.
