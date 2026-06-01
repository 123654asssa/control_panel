# Control Panel Phase 8 — Domain Correction Ledger

Bu patch Phase 7 ustiga o‘rnatiladi.

## Maqsad
Approved bo‘lgan hujjatlar bevosita o‘zgartirilmaydi. Xato miqdor/summa/pul/qarz bo‘lsa:

1. Correction request yaratiladi.
2. Boshliq/admin tasdiqlaydi.
3. Phase 8 `CorrectionLedger` orqali farq alohida yoziladi.
4. Ombor qoldig‘i `StockLedger correction` bilan moslanadi.
5. Pul farqi `MoneyTransaction` correction bilan yoziladi.
6. Qarz farqi `Debt` qoldig‘iga audit bilan qo‘llanadi.
7. Eski approved yozuv o‘z joyida tarix sifatida qoladi.

## Qo‘llab-quvvatlanadigan targetlar

- `stock_entry`
- `stock_output`
- `sale`
- `money_transaction`
- `debt_payment`
- `debt`

## JSON misollar

```json
{"quantity":"12000", "price_per_unit":"3800", "paid_amount":"10000000"}
```

```json
{"amount":"15000000"}
```

```json
{"total_amount":"50000000", "due_date":"2026-06-01"}
```

## Muhim qoida
Bu patch eski approved yozuvlarni edit qilmaydi. Farq ledger sifatida yoziladi.
