# Dayanıklı REST API İstemcisi (BGP 215, Konu 16)

## Problem
Bir API her zaman düzgün yanıt vermez. Bu istemci hava durumu verisini çeker, hataları ayrı ayrı yakalar, geçici hatalarda yeniden dener ve sonucu CSV'ye kaydeder.

## Veri kaynağı
- Open-Meteo: https://open-meteo.com/en/docs (anahtar gerekmez)
- Kullanım koşulları: https://open-meteo.com/en/terms (erişim: 22.12.2026). Ücretsiz katman yalnızca ticari olmayan kullanım içindir: dakikada 600, saatte 5.000, günde 10.000 isteğin altı. Veri lisansı CC BY 4.0'dır.

## Çalıştırma
    pip install -r requirements.txt
    python istemci.py
    python istemci.py --test

## Sonuçlar
| Durum | Davranış | Tekrar denenir mi |
|---|---|---|
| 200 | JSON, CSV'ye çevrilir | - |
| 400 / 404 | Mesaj verilir | Hayır |
| 429 / 5xx | Mesaj verilir | Evet (toplam 3 deneme) |
| Zaman aşımı / bağlantı hatası | Mesaj verilir | Evet (toplam 3 deneme) |

Çıktılar: `outputs/hava_durumu.csv`, `outputs/sicaklik.png`, `outputs/hata_senaryolari.txt`, akış şeması: `docs/akis_semasi.png`

![Sıcaklık](outputs/sicaklik.png)

## Sınırlılıklar
1. Konum kodda sabit (İstanbul).
2. 429 yanıtındaki `Retry-After` başlığı okunmuyor, sabit artan süre bekleniyor.
3. 429, 500 ve zaman aşımı gerçek API'de değil, yerel sahte sunucuda test ediliyor.
4. İstek sayacı program kapanınca sıfırlanıyor.
