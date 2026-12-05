"""Temiz bir arka plan ve HSV renk anahtarı kullanarak turuncu kumaşı görünmez yapar."""
import argparse
from collections import deque
import math
import os
import sys
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PENCERE = "Görünmezlik Pelerini"
MASKE_PENCERESI = "Algılama Maskesi"
RENK_VURGU = (185, 255, 65)
RENK_BEYAZ = (245, 247, 250)
RENK_KOYU = (25, 20, 18)


def konsol_kodlamasini_utf8_yap():
    """Windows'ta terminalin Türkçe karakterleri UTF-8 olarak göstermesini sağlar."""
    for akis in (getattr(sys, "stdout", None), getattr(sys, "stderr", None)):
        if akis is not None and hasattr(akis, "reconfigure"):
            try:
                akis.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, OSError):
                pass


def unicode_fontu_bul(olcek):
    """Türkçe karakterleri destekleyen sistem yazı tipini yükler."""
    boyut = max(12, round(32 * olcek))
    adaylar = (
        r"C:\Windows\Fonts\segoeui.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    for yol in adaylar:
        if os.path.isfile(yol):
            try:
                return ImageFont.truetype(yol, boyut)
            except OSError:
                pass
    return ImageFont.load_default()


def kumas_seffaflik_maskesi(kare):
    """Turuncu rengi algılar, maskeyi temizler ve kenarlarını yumuşatır."""
    hsv_goruntu = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)

    # Turuncu renk algılama
    maske = cv2.inRange(
        hsv_goruntu,
        (8, 100, 150),
        (18, 255, 255)
    )

    # Küçük gürültüleri temizle ve boşlukları doldur
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek)

    seffaflik = maske.astype(np.float32) / 255
    return cv2.GaussianBlur(seffaflik, (5, 5), 0)


def goruntuleri_birlestir(kare, arka_plan, seffaflik):
    """Algılanan bölgeyi kaydedilmiş arka plan görüntüsüyle değiştirir."""
    if arka_plan.shape != kare.shape or seffaflik.shape != kare.shape[:2]:
        raise ValueError("Arka plan ve maske, mevcut kamera karesiyle aynı boyutta olmalıdır.")
    maske_genisletilmis = seffaflik[..., None]
    return np.clip(
        kare * (1 - maske_genisletilmis) + arka_plan * maske_genisletilmis,
        0, 255
    ).astype(np.uint8)


class ArkaPlanYakalayici:
    """Kamerayı durdurmadan, zaman damgalarıyla arka plan karelerini toplar."""
    def __init__(self, geri_sayim=7.0, ornek_sayisi=20):
        self.geri_sayim = geri_sayim
        self.ornek_sayisi = ornek_sayisi
        self.bitis_zamani = None
        self.kareler = deque(maxlen=ornek_sayisi)
        self.arka_plan = None

    @property
    def etkin(self):
        return self.bitis_zamani is not None

    def baslat(self, simdiki_zaman):
        self.bitis_zamani = simdiki_zaman + self.geri_sayim
        self.kareler.clear()

    def guncelle(self, kare, simdiki_zaman):
        if not self.etkin or simdiki_zaman < self.bitis_zamani:
            return False
        if self.kareler and self.kareler[0].shape != kare.shape:
            self.kareler.clear()
        self.kareler.append(kare.copy())
        if len(self.kareler) < self.ornek_sayisi:
            return False
        self.arka_plan = np.median(np.stack(self.kareler), axis=0).astype(np.uint8)
        self.bitis_zamani = None
        self.kareler.clear()
        return True

    def mesaj(self, simdiki_zaman):
        if not self.etkin:
            return ""
        kalan_sure = self.bitis_zamani - simdiki_zaman
        if kalan_sure > 0:
            return f"KUMAŞLA BİRLİKTE KADRAJDAN ÇIKIN / {math.ceil(kalan_sure)}"
        return f"ORTAM BOŞ KALSIN / {len(self.kareler)}/{self.ornek_sayisi}"


def bilgi_etiketi(kare, metin, x, y, olcek=0.5, renk=RENK_VURGU):
    """Görüntünün üzerine yarı saydam bir bilgi etiketi çizer."""
    font = unicode_fontu_bul(olcek)
    taslak = Image.new("RGBA", (1, 1))
    cizici = ImageDraw.Draw(taslak)
    sol, ust, sag, alt = cizici.textbbox((0, 0), metin, font=font)
    metin_genisligi = sag - sol
    metin_yuksekligi = alt - ust
    taban = max(0, alt)
    genislik = metin_genisligi + 24
    yukseklik = metin_yuksekligi + taban + 20
    x, y = max(0, int(x)), max(0, int(y))
    bolge = kare[y:min(y + yukseklik, kare.shape[0]), x:min(x + genislik, kare.shape[1])]
    if not bolge.size:
        return
    cv2.addWeighted(bolge, 0.18, np.full_like(bolge, RENK_KOYU), 0.82, 0, dst=bolge)
    cv2.line(kare, (x, y), (x, y + bolge.shape[0] - 1), renk, 3)
    bolge_resmi = Image.fromarray(cv2.cvtColor(bolge, cv2.COLOR_BGR2RGB)).convert("RGBA")
    bolge_cizici = ImageDraw.Draw(bolge_resmi)
    bolge_cizici.text(
        (12 - sol, 9 - ust),
        metin,
        font=font,
        fill=(RENK_BEYAZ[2], RENK_BEYAZ[1], RENK_BEYAZ[0], 255),
    )
    bolge[:] = cv2.cvtColor(np.asarray(bolge_resmi.convert("RGB")), cv2.COLOR_RGB2BGR)


def pencere_gorunur_mu(pencere):
    """Belirtilen OpenCV penceresinin açık olup olmadığını kontrol eder."""
    try:
        return cv2.getWindowProperty(pencere, cv2.WND_PROP_VISIBLE) >= 1
    except cv2.error:
        return False


def kamera_hata_mesaji(indeks):
    return (
        f"{indeks} numaralı kameradan görüntü alınamıyor. "
        "Diğer kamera uygulamalarını kapatın veya --camera 1 seçeneğini deneyin.\n"
        "macOS kullanıyorsanız Sistem Ayarları > Gizlilik ve Güvenlik > Kamera "
        "bölümünden uygulamaya kamera izni verip yeniden başlatın."
    )


def kendi_kendini_test_et():
    """Kamerayı açmadan turuncu algılama ve görüntü birleştirmeyi sınar."""
    kare = np.full((120, 160, 3), (35, 25, 20), dtype=np.uint8)
    # BGR biçiminde turuncu bir test alanı
    kare[30:90, 40:120] = (0, 140, 255)
    arka_plan = np.full_like(kare, (140, 70, 30))
    seffaflik = kumas_seffaflik_maskesi(kare)
    sonuc = goruntuleri_birlestir(kare, arka_plan, seffaflik)
    if not (
        np.array_equal(sonuc[60, 80], arka_plan[60, 80])
        and np.array_equal(sonuc[5, 5], kare[5, 5])
    ):
        raise RuntimeError("Yapay görüntüyle yapılan görünmezlik testi başarısız oldu.")
    print("BAŞARILI: Turuncu renk algılama ve arka plan birleştirme testi. Kamera açılmadı.")


def calistir(komut_satiri=None):
    """Komut satırı seçeneklerini işler ve canlı kamera uygulamasını başlatır."""
    konsol_kodlamasini_utf8_yap()
    aciklama = "Turuncu kumaşı arka plan görüntüsüyle değiştirerek görünmezlik efekti oluşturur."
    ayristirici = argparse.ArgumentParser(description=aciklama)
    ayristirici.add_argument("--camera", type=int, default=0, help="Kamera numarası (varsayılan: 0)")
    ayristirici.add_argument("--width", type=int, default=1280, help="İstenen kamera genişliği")
    ayristirici.add_argument("--height", type=int, default=720, help="İstenen kamera yüksekliği")
    ayristirici.add_argument("--countdown", type=float, default=7, help="Kadrajdan çıkmak için geri sayım (saniye)")
    ayristirici.add_argument("--samples", type=int, default=20, help="Birleştirilecek arka plan karesi sayısı")
    ayristirici.add_argument("--no-mirror", action="store_true", help="Kamera görüntüsünü aynalama")
    ayristirici.add_argument("--self-test", action="store_true", help="Kamerayı açmadan testleri çalıştır")
    secenekler = ayristirici.parse_args(komut_satiri)

    if secenekler.width < 160 or secenekler.height < 120:
        ayristirici.error("Kamera boyutları en az 160 x 120 olmalıdır.")
    if not math.isfinite(secenekler.countdown) or not 0 <= secenekler.countdown <= 60:
        ayristirici.error("Geri sayım 0 ile 60 saniye arasında olmalıdır.")
    if not 1 <= secenekler.samples <= 60:
        ayristirici.error("Örnek sayısı 1 ile 60 arasında olmalıdır.")

    kamera = None
    try:
        if secenekler.self_test:
            kendi_kendini_test_et()
            return 0

        arka_uclu = cv2.CAP_AVFOUNDATION if sys.platform == "darwin" else cv2.CAP_ANY
        kamera = cv2.VideoCapture(secenekler.camera, arka_uclu)
        if not kamera.isOpened():
            raise RuntimeError(kamera_hata_mesaji(secenekler.camera))
        kamera.set(cv2.CAP_PROP_FRAME_WIDTH, secenekler.width)
        kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, secenekler.height)
        kamera.set(cv2.CAP_PROP_FPS, 30)
        kamera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        cv2.namedWindow(PENCERE, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(PENCERE, secenekler.width, secenekler.height)
        yakalayici = ArkaPlanYakalayici(secenekler.countdown, secenekler.samples)
        maske_goster = False
        ilk_kare = True
        onceki_zaman, fps = time.perf_counter(), 0.0

        print("Otomatik hazırlık: HAZIR yazısı görünene kadar turuncu kumaşla birlikte kadrajdan çıkın.")
        print("Ardından geri dönüp kumaşı kameraya gösterin.")
        print("B: Arka planı yeniden yakala | M: Maskeyi göster/gizle | Q/Esc: Çıkış")

        while True:
            basarili, orijinal_kare = kamera.read()
            if not basarili or orijinal_kare is None:
                raise RuntimeError(kamera_hata_mesaji(secenekler.camera))

            # Kamera 4K görüntü verse bile işlem boyutunu ve bellek kullanımını sınırla.
            oran = min(1.0, 1280 / orijinal_kare.shape[1], 720 / orijinal_kare.shape[0])
            if oran < 1:
                orijinal_kare = cv2.resize(
                    orijinal_kare,
                    (max(1, round(orijinal_kare.shape[1] * oran)),
                     max(1, round(orijinal_kare.shape[0] * oran)))
                )

            kare = orijinal_kare if secenekler.no_mirror else cv2.flip(orijinal_kare, 1)
            simdiki_zaman = time.perf_counter()
            if ilk_kare:
                yakalayici.baslat(simdiki_zaman)
                ilk_kare = False
            if yakalayici.arka_plan is not None and yakalayici.arka_plan.shape != kare.shape:
                yakalayici.arka_plan = None
                yakalayici.baslat(simdiki_zaman)

            yakalayici.guncelle(kare, simdiki_zaman)
            seffaflik = kumas_seffaflik_maskesi(kare)
            cikti = kare.copy()
            if yakalayici.arka_plan is not None and not yakalayici.etkin:
                cikti = goruntuleri_birlestir(kare, yakalayici.arka_plan, seffaflik)

            anlik_fps = 1 / max(simdiki_zaman - onceki_zaman, 1e-6)
            fps = anlik_fps if not fps else 0.9 * fps + 0.1 * anlik_fps
            onceki_zaman = simdiki_zaman
            yukseklik, genislik = kare.shape[:2]

            bilgi_etiketi(cikti, "GÖRÜNMEZLİK PELERİNİ", 20, 20)
            bilgi_etiketi(cikti, f"{fps:04.1f} FPS", max(20, genislik - 145), 20)
            bilgi_etiketi(cikti, "B: ARKA PLAN  /  M: MASKE  /  Q: ÇIKIŞ", 20, yukseklik - 48, olcek=0.42)
            if yakalayici.etkin:
                bilgi_etiketi(cikti, yakalayici.mesaj(simdiki_zaman), 20, yukseklik // 2)
            else:
                bilgi_etiketi(cikti, "HAZIR / TURUNCU KUMAŞI GÖSTERİN", 20, 66)

            if maske_goster:
                if pencere_gorunur_mu(MASKE_PENCERESI):
                    cv2.imshow(MASKE_PENCERESI, (seffaflik * 255).astype(np.uint8))
                else:
                    maske_goster = False

            cv2.imshow(PENCERE, cikti)
            tus = cv2.waitKey(1) & 0xFF
            if tus in (ord("q"), ord("Q"), 27) or not pencere_gorunur_mu(PENCERE):
                break
            if tus in (ord("b"), ord("B")):
                yakalayici.baslat(time.perf_counter())
            elif tus in (ord("m"), ord("M")):
                maske_goster = not maske_goster
                if maske_goster:
                    cv2.namedWindow(MASKE_PENCERESI, cv2.WINDOW_NORMAL)
                    cv2.imshow(MASKE_PENCERESI, (seffaflik * 255).astype(np.uint8))
                elif pencere_gorunur_mu(MASKE_PENCERESI):
                    cv2.destroyWindow(MASKE_PENCERESI)
        return 0

    except KeyboardInterrupt:
        return 0
    except (RuntimeError, ValueError, OSError, cv2.error) as hata:
        print(f"Görünmezlik Pelerini: {hata}", file=sys.stderr)
        return 1
    finally:
        if kamera is not None:
            kamera.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    konsol_kodlamasini_utf8_yap()
    raise SystemExit(calistir())
