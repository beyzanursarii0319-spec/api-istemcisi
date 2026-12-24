# Akış şeması
```mermaid
flowchart TD
    A[Başla] --> B[GET isteği gönder, sayacı artır]
    B --> C{Yanıt geldi mi?}
    C -- Zaman aşımı / bağlantı hatası --> R{Deneme hakkı var mı?}
    C -- Evet --> D{Durum kodu}
    D -- 200 --> E[CSV ve grafik kaydet]
    D -- 429 / 5xx --> R
    D -- 400 / 404 / diğer --> H[Hata mesajı ver]
    R -- Evet --> W[Bekle] --> B
    R -- Hayır --> H
    E --> S[Bitir]
    H --> S
```
