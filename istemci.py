"""Dayanıklı REST API istemcisi (Open-Meteo, API anahtarı gerektirmez).

Kullanım:
    python istemci.py          # veriyi çeker, CSV ve grafik üretir
    python istemci.py --test   # hata senaryolarını çalıştırıp kaydeder
"""
import csv
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # ekran açmadan PNG kaydetmek için
import matplotlib.pyplot as plt
import requests

URL = "https://api.open-meteo.com/v1/forecast"
PARAMETRELER = {
    "latitude": 41.01,   # İstanbul
    "longitude": 28.98,
    "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
    "forecast_days": 3,
    "timezone": "auto",
}
CIKTI = Path("outputs")
istek_sayaci = 0  # bonus: gönderilen toplam HTTP isteği


def durum_mesaji(kod):
    """HTTP durum kodunu anlaşılır bir mesaja çevirir."""
    if kod == 200:
        return "200: Başarılı."
    if kod == 400:
        return "400: Hatalı istek. Parametreleri kontrol edin."
    if kod == 404:
        return "404: Adres bulunamadı. URL'yi kontrol edin."
    if kod == 429:
        return "429: Çok fazla istek. Biraz bekleyin."
    if 500 <= kod < 600:
        return f"{kod}: Sunucu hatası."
    return f"{kod}: Beklenmeyen durum kodu."


def veri_cek(url, params=None, deneme=3, zaman_asimi=10, bekleme=1):
    """GET isteği atar. Başarılıysa JSON (sözlük), değilse None döner.

    Zaman aşımı, bağlantı hatası, 429 ve 5xx geçici olabileceği için tekrar
    denenir. 400 ve 404 tekrar denenmez: aynı istek yine aynı hatayı verir.
    """
    global istek_sayaci
    for sira in range(1, deneme + 1):
        istek_sayaci += 1
        try:
            yanit = requests.get(url, params=params, timeout=zaman_asimi)
        except requests.Timeout:
            print(f"[{sira}/{deneme}] Zaman aşımı: sunucu süresinde yanıt vermedi.")
        except requests.ConnectionError:
            print(f"[{sira}/{deneme}] Bağlantı hatası: internet veya adresi kontrol edin.")
        except requests.RequestException as hata:
            print(f"İstek gönderilemedi: {hata}")
            return None
        else:
            kod = yanit.status_code
            print(f"[{sira}/{deneme}] {durum_mesaji(kod)}")
            if kod == 200:
                try:
                    return yanit.json()
                except ValueError:
                    print("Yanıt geçerli bir JSON değil.")
                    return None
            if kod != 429 and kod < 500:
                return None
        if sira < deneme:
            time.sleep(bekleme * sira)  # her denemede biraz daha uzun bekle
    print("Tüm denemeler başarısız oldu.")
    return None


def csv_kaydet(veri, dosya):
    """JSON içindeki 'hourly' listelerini satır satır CSV'ye yazar."""
    saatlik = veri["hourly"]
    basliklar = list(saatlik.keys())
    with open(dosya, "w", newline="", encoding="utf-8") as f:
        yazici = csv.writer(f)
        yazici.writerow(basliklar)
        yazici.writerows(zip(*(saatlik[b] for b in basliklar)))
    print(f"CSV kaydedildi: {dosya} ({len(saatlik['time'])} satır)")


def grafik_kaydet(veri, dosya):
    """Saatlik sıcaklık grafiğini PNG olarak kaydeder."""
    saatlik = veri["hourly"]
    plt.figure(figsize=(10, 4))
    plt.plot(saatlik["temperature_2m"])
    plt.title("İstanbul saatlik sıcaklık tahmini (Open-Meteo)")
    plt.xlabel("Başlangıçtan itibaren saat")
    plt.ylabel("Sıcaklık (°C)")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(dosya)
    plt.close()
    print(f"Grafik kaydedildi: {dosya}")


class TestSunucusu(BaseHTTPRequestHandler):
    """429, 500 ve zaman aşımını güvenle denemek için yerel sahte sunucu."""

    def do_GET(self):
        if self.path == "/yavas":
            time.sleep(2)
        kod = {"/429": 429, "/500": 500}.get(self.path, 200)
        try:
            self.send_response(kod)
            self.end_headers()
            self.wfile.write(b"{}")
        except OSError:
            pass  # istemci beklemeyi bırakmış olabilir

    def log_message(self, *args):
        pass


class Kopyala:
    """print çıktısını hem ekrana hem dosyaya yazar."""

    def __init__(self, ekran, dosya):
        self.ekran, self.dosya = ekran, dosya

    def write(self, metin):
        self.ekran.write(metin)
        self.dosya.write(metin)

    def flush(self):
        self.ekran.flush()
        self.dosya.flush()


def hata_testleri():
    """Hata senaryolarını çalıştırır."""
    sunucu = ThreadingHTTPServer(("127.0.0.1", 0), TestSunucusu)
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    yerel = f"http://127.0.0.1:{sunucu.server_port}"
    senaryolar = [
        ("Yanlış adres (404)", "https://api.open-meteo.com/v1/olmayan", None, 10),
        ("Hatalı parametre (400)", URL, {**PARAMETRELER, "latitude": 999}, 10),
        ("429 (yerel test sunucusu)", yerel + "/429", None, 5),
        ("500 (yerel test sunucusu)", yerel + "/500", None, 5),
        ("Zaman aşımı (yerel test sunucusu)", yerel + "/yavas", None, 1),
    ]
    for ad, url, params, sure in senaryolar:
        print(f"\n--- {ad} ---")
        veri_cek(url, params, zaman_asimi=sure)
    sunucu.shutdown()


def main():
    CIKTI.mkdir(exist_ok=True)
    if "--test" in sys.argv:
        with open(CIKTI / "hata_senaryolari.txt", "w", encoding="utf-8") as f:
            ekran = sys.stdout
            sys.stdout = Kopyala(ekran, f)
            hata_testleri()
            print(f"\nToplam istek sayısı: {istek_sayaci}")
            sys.stdout = ekran
        return
    veri = veri_cek(URL, PARAMETRELER)
    if veri:
        csv_kaydet(veri, CIKTI / "hava_durumu.csv")
        grafik_kaydet(veri, CIKTI / "sicaklik.png")
    print(f"Toplam istek sayısı: {istek_sayaci}")


if __name__ == "__main__":
    main()
