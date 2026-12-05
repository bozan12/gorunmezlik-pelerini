"""Görünmezlik pelerini uygulamasının birim testleri."""
import unittest

import cv2
import numpy as np

import gorunmezlik_pelerini as uygulama


class RenkAlgilamaTestleri(unittest.TestCase):
    def test_turuncu_hsv_araligi_algilanir(self):
        for ton in (8, 12, 18):
            with self.subTest(ton=ton):
                hsv = np.full((80, 80, 3), (ton, 220, 220), dtype=np.uint8)
                kare = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
                maske = uygulama.kumas_seffaflik_maskesi(kare)
                self.assertEqual(float(maske[40, 40]), 1.0)

    def test_turuncu_olmayan_renkler_algilanmaz(self):
        for ton in (0, 5, 19, 25, 60, 100):
            with self.subTest(ton=ton):
                hsv = np.full((80, 80, 3), (ton, 220, 220), dtype=np.uint8)
                kare = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
                maske = uygulama.kumas_seffaflik_maskesi(kare)
                self.assertEqual(float(maske[40, 40]), 0.0)

    def test_dusuk_doygunluk_ve_parlaklik_algilanmaz(self):
        ornekler = ((12, 70, 220), (12, 220, 100))
        for hsv_degeri in ornekler:
            with self.subTest(hsv=hsv_degeri):
                hsv = np.full((80, 80, 3), hsv_degeri, dtype=np.uint8)
                kare = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
                self.assertEqual(float(uygulama.kumas_seffaflik_maskesi(kare)[40, 40]), 0.0)

    def test_kucuk_gurultu_temizlenir_kenar_yumusatilir(self):
        kare = np.zeros((80, 80, 3), dtype=np.uint8)
        turuncu = cv2.cvtColor(np.uint8([[[12, 220, 220]]]), cv2.COLOR_HSV2BGR)[0, 0]
        kare[20:60, 20:60] = turuncu
        kare[5, 5] = turuncu
        maske = uygulama.kumas_seffaflik_maskesi(kare)
        self.assertEqual(float(maske[5, 5]), 0.0)
        self.assertEqual(float(maske[40, 40]), 1.0)
        self.assertTrue(np.any((maske > 0) & (maske < 1)))
        self.assertTrue(np.isfinite(maske).all())


class GoruntuBirlestirmeTestleri(unittest.TestCase):
    def test_turuncu_bolge_arka_planla_degistirilir(self):
        kare = np.zeros((80, 120, 3), dtype=np.uint8)
        turuncu = cv2.cvtColor(np.uint8([[[12, 220, 220]]]), cv2.COLOR_HSV2BGR)[0, 0]
        kare[:, :40] = turuncu
        kare[:, 40:80] = (0, 200, 0)
        kare[:, 80:] = (100, 100, 100)
        arka_plan = np.full_like(kare, (180, 40, 20))
        maske = uygulama.kumas_seffaflik_maskesi(kare)
        cikti = uygulama.goruntuleri_birlestir(kare, arka_plan, maske)
        np.testing.assert_array_equal(cikti[40, 20], arka_plan[40, 20])
        np.testing.assert_array_equal(cikti[40, 60:], kare[40, 60:])

    def test_alfa_karisimi_dogru_hesaplanir(self):
        kare = np.zeros((4, 4, 3), dtype=np.uint8)
        arka_plan = np.full_like(kare, 200)
        alfa = np.full((4, 4), 0.25, dtype=np.float32)
        cikti = uygulama.goruntuleri_birlestir(kare, arka_plan, alfa)
        np.testing.assert_array_equal(cikti, np.full_like(kare, 50))

    def test_boyut_uyusmazliginda_hata_verilir(self):
        kare = np.zeros((4, 4, 3), dtype=np.uint8)
        arka_plan = np.zeros_like(kare)
        with self.assertRaises(ValueError):
            uygulama.goruntuleri_birlestir(kare, arka_plan[:2], np.zeros((4, 4)))
        with self.assertRaises(ValueError):
            uygulama.goruntuleri_birlestir(kare, arka_plan, np.zeros((2, 2)))

    def test_turkce_bilgi_etiketi_karakterleri_cizilir(self):
        kare = np.zeros((120, 320, 3), dtype=np.uint8)
        uygulama.bilgi_etiketi(kare, "KUMAŞLA BİRLİKTE ÇIKIŞ", 20, 20)
        self.assertTrue(np.any(kare[20:80, 20:300] != 0))


class ArkaPlanYakalayiciTestleri(unittest.TestCase):
    def test_geri_sayim_ve_ortanca_arka_plan(self):
        yakalayici = uygulama.ArkaPlanYakalayici(geri_sayim=2, ornek_sayisi=3)
        kare = np.full((4, 4, 3), 40, dtype=np.uint8)
        yakalayici.baslat(10)
        self.assertFalse(yakalayici.guncelle(kare, 11.9))
        self.assertEqual(len(yakalayici.kareler), 0)
        self.assertFalse(yakalayici.guncelle(kare, 12))
        self.assertFalse(yakalayici.guncelle(np.full_like(kare, 255), 12.1))
        self.assertTrue(yakalayici.guncelle(kare, 12.2))
        np.testing.assert_array_equal(yakalayici.arka_plan, kare)
        self.assertFalse(yakalayici.etkin)
        self.assertEqual(len(yakalayici.kareler), 0)

    def test_yeniden_baslatma_ornekleri_temizler(self):
        yakalayici = uygulama.ArkaPlanYakalayici(geri_sayim=0, ornek_sayisi=2)
        yakalayici.baslat(0)
        kare = np.full((4, 4, 3), 50, dtype=np.uint8)
        yakalayici.guncelle(kare, 0)
        yakalayici.baslat(1)
        self.assertEqual(len(yakalayici.kareler), 0)


class KomutSatiriTestleri(unittest.TestCase):
    def test_kendi_kendine_test_kamerayi_acmaz(self):
        self.assertEqual(uygulama.calistir(["--self-test"]), 0)

    def test_gecersiz_ayarlar_reddedilir(self):
        for secenekler in (("--samples", "0"), ("--countdown", "nan"), ("--width", "0")):
            with self.subTest(secenekler=secenekler):
                with self.assertRaises(SystemExit) as hata:
                    uygulama.calistir(list(secenekler))
                self.assertEqual(hata.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
