# Görüntü İşleme ve Nesne Konum Analizi

BMT317 Algoritmalar dönem projesi. Beyaz arka plan üzerindeki ayrık geometrik nesnelerin merkezleri OpenCV ile bulunur; merkezler arasındaki en yakın çift ve merkezlerin dışbükey sınırı proje kapsamında geliştirilen algoritmalarla hesaplanır.

## Problem tanımı ve amaç

Bir görüntüdeki nesnelerin konumlarını analiz etmek, örneğin basit bir üretim sahnesindeki nesnelerin birbirine yakınlığını ve kapladıkları alanı incelemek için yararlıdır. Bu proje kontrollü sentetik görüntülerde bu problemi ele alır; gerçek bir üretim ortamında doğrulandığı iddia edilmez. Amaç aynı en yakın çift problemini iki yaklaşımla çözmek ve algoritmaların doğruluğunu, zamanını, belleğini ve ölçeklenmesini karşılaştırmaktır.

## Web arayüzü (Canlı Tezgâh)

`baslat.command` dosyasına çift tıklayın veya:

```bash
python -m src.web
```

Tarayıcıda `http://127.0.0.1:8317` açılır. Sekmeler: üretim bandı videosu, insan ve algoritma oyunu, adım adım görselleştirme, Brute Force ve Böl ve Yönet yarışı, serbest deneme. İnternet gerekmez. Bant videosu bir simülasyondur ve `python -m src.generate_video` ile yeniden üretilir.

## Kullanılan algoritmalar

| Algoritma | İşlev | Zaman | Ek bellek |
|---|---|---|---|
| Closest Pair — Brute Force | Tüm çiftleri karşılaştırır | O(n²) | O(1) |
| Closest Pair — Divide and Conquer | Noktaları bölerek en yakın çifti bulur | O(n log n) | O(n) |
| Closest Pair — Yaklaşık (Z-sırası) | Sıralama eğrisinde k komşuya bakar; minimumu garanti etmez | O(n log n + nk) | O(n) |
| Convex Hull — Divide and Conquer | İki yarının sınırını birleştirir | O(n log n) | O(n) |
| Convex Hull — Graham Scan | Merkezlerin dışbükey sınırını bulur | O(n log n) | O(n) |
| Merge Sort | Noktaları veya verilen anahtara göre öğeleri sıralar | O(n log n) | O(n) |

En yakın çiftte sıralamalar başlangıçta Merge Sort ile yapılır; özyinelemeli çağrılarda yeniden sıralama yapılmaz. Karmaşıklıklar temel aritmetik işlemler ve küme işlemleri için olağan sabit zaman varsayımına dayanır.

## Algoritmaların tasarım yaklaşımları

Brute Force, tüm aday çiftleri inceler. Divide and Conquer ve Merge Sort, problemi alt problemlere ayırıp sonuçları birleştirir. Graham Scan ise açısal sıralamadan sonra dönüş yönlerini kontrol eden bir geometrik taramadır. Temel algoritmalar `src/` altında uygulanmıştır; OpenCV görüntü işleme ve çizim için kullanılır.

## Kullanılan teknolojiler

Python 3.13, OpenCV, NumPy, Matplotlib ve pytest. Paket sürümleri `requirements.txt` içindedir.

## Kurulum talimatları (macOS)

Python 3.13 kurulu olmalıdır. Terminalde proje klasöründen:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Uygulamanın çalıştırılması

```bash
python -m src.main --image data/images/ornek1.png
python -m src.main --image data/images/ornek2.png --show-coordinates
python -m src.main --image data/images/uretim_kritik.png --threshold 100
```

Çıktılar ve analiz JSON raporları `data/results/` altına kaydedilir; aynı isimli bir görüntü tekrar işlendiğinde sonuçlar üzerine yazılır. `--threshold` eşik değeri piksel cinsindendir; varsayılan 100’dür ve eşikten küçük merkez mesafesi kritik kabul edilir, eşit mesafe normaldir. Web arayüzünde ise varsayılan eşik 120 pikseldir ve kaydırıcıyla değiştirilebilir. JSON raporu görüntü boyutunu, merkezleri, en yakın çifti, eşiği, durumu ve dağılım alanını içerir. Yüzde, nesnelerin fiziksel kaplama oranı değil, merkezlerin oluşturduğu dışbükey bölgenin görüntü alanına oranıdır. Merkezler arası mesafe gerçek çarpışma veya fiziksel güvenlik tespiti değildir. Mavi noktalar merkezleri, kırmızı çizgi en yakın çifti, yeşil çizgiler merkezlerin dışbükey sınırını gösterir. Çizgiler çakıştığında kırmızı çizgi yeşil çizgiyi örter. Örnekleri yeniden üretmek için `python -m src.generate_examples` çalıştırılabilir.

## Örnek görüntü sonuçları

| Görüntü | Nesne sayısı | En yakın mesafe |
|---|---:|---:|
| [Örnek 1](data/images/ornek1.png) | 3 | 180,28 piksel |
| [Örnek 2](data/images/ornek2.png) | 12 | 120,00 piksel |
| [Örnek 3](data/images/ornek3.png) | 5 | 182,00 piksel |

![Örnek 1 sonucu](data/results/ornek1_sonuc.png)
![Örnek 2 sonucu](data/results/ornek2_sonuc.png)
![Örnek 3 sonucu](data/results/ornek3_sonuc.png)

## Üretim hattı simülasyonu

Bu üstten görünüşlü görüntüler gerçek üretim hattı fotoğrafları değil, tekrarlanabilir sentetik senaryolardır. 100 piksel eşikle beklenen ve test edilen sonuçlar:

| Senaryo | Nesne | En yakın merkez mesafesi | Durum | Dağılım alanı |
|---|---:|---:|---|---:|
| [Normal aralık](data/results/uretim_normal_sonuc.png) | 4 | 160 px | Normal | 25.600 px² (%10,67) |
| [Kritik yakınlık](data/results/uretim_kritik_sonuc.png) | 4 | 60 px | Kritik Yakınlık | 17.600 px² (%7,33) |
| [Geniş dağılım](data/results/uretim_genis_sonuc.png) | 4 | 280 px | Normal | 134.400 px² (%56) |

Girdiler `python -m src.generate_production_scenarios` ile yeniden üretilebilir. Uygulama çalıştırıldığında raporlar `data/results/uretim_*_rapor.json` dosyalarına kaydedilir.

## Performans karşılaştırmaları

Ölçümler [performans raporunda](reports/performance_analysis.md) (100–50.000 nokta, bütün algoritmalar), dağılım, çözüm kalitesi ve işlem sayısı deneyleri [ek deney raporundadır](reports/deney_analizi.md).

```bash
python -m src.benchmark     # Brute Force 50.000 dahil olduğu için uzun sürer
python -m src.experiments
```

![En yakın çift süre grafiği](data/results/closest_pair_sure.png)
![Algoritma süre grafiği](data/results/algoritmalar_sure.png)
![Teori ve ölçüm](data/results/islem_sayisi.png)

## Testlerin çalıştırılması

```bash
python -m pytest -q
```

## Proje klasör yapısı

```text
src/                    Algoritmalar, görüntü analizi ve benchmark
tests/                 pytest doğruluk ve entegrasyon testleri
data/images/           Tekrarlanabilir örnek görüntüler
data/results/          Sonuç görüntüleri, deney CSV ve grafikleri
reports/               Performans analizi ve proje kontrol raporu
teslim/                Proje raporu ve sunum
requirements.txt       Python bağımlılıkları
```

## Sınırlılıklar

- Nesne tespiti açık renkli arka plan ve birbirine değmeyen koyu nesneler varsayar. Mesafeler merkezler arasıdır ve piksel cinsindendir.
- Bant videosu simülasyondur; gerçek üretim ortamında doğrulama yapılmamıştır.
- Yaklaşık yöntem en yakın çifti garanti etmez.
- Ölçümler tek bir bilgisayara aittir.
