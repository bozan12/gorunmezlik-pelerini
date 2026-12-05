# Görünmezlik Pelerini (Invisibility Cloak)

Python, OpenCV ve NumPy kullanılarak geliştirilen gerçek zamanlı bir kamera uygulamasıdır. Turuncu kumaşı algılayarak bulunduğu alanı önceden kaydedilmiş arka plan görüntüsüyle değiştirir ve görünmezlik efekti oluşturur.

## Gereksinimler

- Python 3.12
- Web kamerası
- Turuncu, mat bir kumaş
- Sabit kamera ve dengeli aydınlatma

## Kurulum

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows için sanal ortamı etkinleştirme:

```bash
.venv\Scripts\activate
```

## Çalıştırma

```bash
python gorunmezlik_pelerini.py
```

macOS kullanıcıları `Start.command` dosyasını kullanarak da uygulamayı başlatabilir.

## Kullanım

1. Uygulama açıldığında 7 saniyelik geri sayım başlar.
2. Bu sırada kumaşla birlikte kamera görüş alanından çıkın.
3. Arka plan oluşturulurken odanın boş kalmasını sağlayın.
4. Hazır mesajı göründüğünde kumaşı tekrar kameraya gösterin.
5. Turuncu kumaş algılanarak arka plan görüntüsüyle değiştirilir.

## Klavye Kontrolleri

| Tuş | İşlev |
|---|---|
| B | Arka planı yeniden yakalama |
| M | Algılama maskesini gösterme/gizleme |
| Q / ESC | Uygulamadan çıkış |

## Nasıl Çalışır?

- **Görüntü Yakalama:** OpenCV ile kameradan görüntü alınır.
- **Arka Plan Oluşturma:** NumPy ile 20 görüntü karesinin medyanı hesaplanır.
- **Renk Algılama:** HSV renk uzayında turuncu kumaş belirlenir.
- **Maske Temizleme:** Morfolojik işlemlerle gürültüler azaltılır.
- **Görüntü Birleştirme:** Algılanan kumaş alanı arka plan görüntüsüyle değiştirilir.

## Testler

Kamera kullanmadan öz testi çalıştırma:

```bash
python gorunmezlik_pelerini.py --self-test
```

Birim testlerini çalıştırma:

```bash
python -m unittest discover -s tests -v
```

## Proje Dosyaları

```text
Gorunmezlik-Pelerini/
├── gorunmezlik_pelerini.py
├── requirements.txt
├── Start.command
├── tests/
│   ├── test_cloak.py
│   └── test_delivery.py
├── .gitignore
└── README.md
```

## Kullanılan Teknolojiler

- Python
- OpenCV
- NumPy

**Not:** Daha iyi sonuç almak için kameranın sabit tutulması ve kumaşın yeterli ışık altında kullanılması önerilir.