# O‘zgarishlar tarixi

## [1.0.0]
### Xavfsizlik
- `PUT /api/state` orqali yuborilgan xotiralar ham serverda tekshiriladi (tuyg‘u, uzunlik, sana).

## [0.9.0]
### Qo‘shildi
- Xotira daftari (`POST /api/memories`), tuyg‘u va matn tekshiruvi.
- `--lan` rejimi: telefondan ochish.
- Unit testlar va API testlari.
### O‘zgardi
- So‘rov hajmi chegarasi 2 MB dan 1 MB ga tushirildi.
### Tuzatildi
- Noto‘g‘ri `Content-Length` sarlavhasi serverni javobsiz qoldirardi.
- Xotira sanasi tekshirilmasdan saqlanardi (endi YYYY-MM-DD yoki bugungi sana).
