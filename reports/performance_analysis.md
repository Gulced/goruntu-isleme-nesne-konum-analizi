# Performans Analizi

## Deney ortamı
- Platform: macOS-26.6-arm64-arm-64bit-Mach-O; işlemci: arm
- Python 3.13.13, NumPy 2.5.5, OpenCV 5.1.0, Matplotlib 3.11.2.

## Kullanılan veri büyüklükleri
100, 1000, 5000, 10000, 50000 nokta.

## Veri üretim yöntemi
Her boyutta seed 317 + nokta sayısı ile bağımsız yerel rastgele üreteç; x ve y [-1.000.000, 1.000.000] aralığında tamsayıdır. Her algoritma aynı boyut için aynı noktaları kullanır.

## Big-O zaman ve bellek karmaşıklıkları
| Algoritma | Zaman | Ek bellek |
|---|---|---|
| Closest Pair Brute Force | O(n²) | O(1) |
| Closest Pair Divide and Conquer | O(n log n) | O(n) |
| Closest Pair Yaklaşık (Z-sırası, k=4) | O(n log n + nk) | O(n) |
| Convex Hull Divide and Conquer | O(n log n) | O(n) |
| Convex Hull Graham Scan | O(n log n) | O(n) |
| Merge Sort | O(n log n) | O(n) |

## Ölçüm yöntemi
Her boyut ve algoritma için bağımsız pilotun ardından 5 ayrı süre ölçümü yapılır; ortalama, medyan ve örnek standart sapması kaydedilir. perf_counter yalnızca algoritma çağrısını ölçer; veri üretimi ve doğrulama hariçtir. tracemalloc ayrı bir çağrıda başlatılır, tepe Python tahsisi ölçülür. Her çağrının süreç sınırı 1800 saniyedir; pilotun tekrarlar için öngördüğü toplam 1500 saniyeyi aşarsa deney atlanır. Brute Force dahil bütün boyutlar ölçülür. Bellek çağrısı da süre sınırına tabidir; bu çağrı atlanırsa tamamlanan süre ölçümleri kısmi olarak korunur.

## Çalışma süresi karşılaştırmaları
| Algoritma | Nokta | Tekrar | Ortalama (s) | Medyan (s) | Std. sapma (s) | Optimale uzaklık (%) | Durum |
|---|---:|---:|---:|---:|---:|---:|---|
| Closest Pair - Brute Force | 100 | 5 | 0.000362 | 0.000359 | 0.000017 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Divide and Conquer | 100 | 5 | 0.000215 | 0.000213 | 0.000003 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Yaklasik (Z-sirasi) | 100 | 5 | 0.000134 | 0.000134 | 0.000002 | 0.000000 | tamamlandi  |
| Convex Hull - Graham Scan | 100 | 5 | 0.000165 | 0.000158 | 0.000012 | — | tamamlandi  |
| Convex Hull - Divide and Conquer | 100 | 5 | 0.000163 | 0.000155 | 0.000015 | — | tamamlandi  |
| Merge Sort | 100 | 5 | 0.000049 | 0.000048 | 0.000002 | — | tamamlandi  |
| Closest Pair - Brute Force | 1000 | 5 | 0.038549 | 0.038475 | 0.000530 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Divide and Conquer | 1000 | 5 | 0.003707 | 0.003708 | 0.000086 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Yaklasik (Z-sirasi) | 1000 | 5 | 0.001461 | 0.001470 | 0.000017 | 0.000000 | tamamlandi  |
| Convex Hull - Graham Scan | 1000 | 5 | 0.002183 | 0.002179 | 0.000011 | — | tamamlandi  |
| Convex Hull - Divide and Conquer | 1000 | 5 | 0.001841 | 0.001832 | 0.000039 | — | tamamlandi  |
| Merge Sort | 1000 | 5 | 0.000746 | 0.000742 | 0.000014 | — | tamamlandi  |
| Closest Pair - Brute Force | 5000 | 5 | 0.948671 | 0.949831 | 0.007365 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Divide and Conquer | 5000 | 5 | 0.017078 | 0.017032 | 0.000119 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Yaklasik (Z-sirasi) | 5000 | 5 | 0.007899 | 0.007877 | 0.000115 | 0.000000 | tamamlandi  |
| Convex Hull - Graham Scan | 5000 | 5 | 0.013807 | 0.013803 | 0.000069 | — | tamamlandi  |
| Convex Hull - Divide and Conquer | 5000 | 5 | 0.009559 | 0.009542 | 0.000076 | — | tamamlandi  |
| Merge Sort | 5000 | 5 | 0.004397 | 0.004383 | 0.000055 | — | tamamlandi  |
| Closest Pair - Brute Force | 10000 | 5 | 3.787791 | 3.782135 | 0.042876 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Divide and Conquer | 10000 | 5 | 0.037407 | 0.037418 | 0.000108 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Yaklasik (Z-sirasi) | 10000 | 5 | 0.016463 | 0.016470 | 0.000103 | 0.000000 | tamamlandi  |
| Convex Hull - Graham Scan | 10000 | 5 | 0.030218 | 0.030199 | 0.000127 | — | tamamlandi  |
| Convex Hull - Divide and Conquer | 10000 | 5 | 0.019987 | 0.019540 | 0.000858 | — | tamamlandi  |
| Merge Sort | 10000 | 5 | 0.009704 | 0.009703 | 0.000167 | — | tamamlandi  |
| Closest Pair - Brute Force | 50000 | 5 | 94.386642 | 94.262626 | 0.564872 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Divide and Conquer | 50000 | 5 | 0.229939 | 0.228638 | 0.005352 | — | tamamlandi Mesafeler karşılaştırıldı |
| Closest Pair - Yaklasik (Z-sirasi) | 50000 | 5 | 0.097286 | 0.097325 | 0.001081 | 0.000000 | tamamlandi  |
| Convex Hull - Graham Scan | 50000 | 5 | 0.184707 | 0.183637 | 0.006019 | — | tamamlandi  |
| Convex Hull - Divide and Conquer | 50000 | 5 | 0.112824 | 0.110871 | 0.006908 | — | tamamlandi  |
| Merge Sort | 50000 | 5 | 0.059528 | 0.059166 | 0.000951 | — | tamamlandi  |

## Bellek kullanımı
Süre sınırına takılan bellek ölçümlerinin CSV alanı boş bırakılır; tamamlanan süreler kısmi olarak korunur. Süre sınırı, veri üretimi ve doğrulama dahil bütün çalışan sürecin duvar saatini kapsar. Tepe değerleri CSV ve bellek grafiğindedir. tracemalloc yalnızca Python tarafından izlenen tahsisleri gösterir; toplam süreç veya sistem belleği değildir. Girdi üretimi izleme başlamadan yapılır; sonuç ve algoritmanın geçici tahsisleri dahildir. Ölçüm ve teorik ek bellek farklı kavramlardır.

## Doğruluk ve çözüm kalitesi
Merge Sort çıktısının sırası ve çokluğu tam kontrol edilir. Hull köşelerinin girişte bulunması ve kesin dışbükeyliği tam; kapsama ise 200'e kadar deterministik örnek üzerinde kontrol edilir. İki Closest Pair tamamlandığında minimum mesafeler karşılaştırılır; farklı eşit mesafeli çiftler kabul edilir. Brute Force atlandığında Divide and Conquer için yalnızca dönen çiftin geçerliliği ve mesafesi kontrol edilir; bu minimumluğu kanıtlamaz. Graham Scan ve Divide and Conquer sınır köşeleri birebir karşılaştırılır. Yaklaşık yöntemin çözüm kalitesi, bulduğu mesafenin kesin en küçük mesafeden yüzde sapmasıyla ölçülür.

## Ölçeklenebilirlik
Zaman ve bellek grafikleri boyut büyüdükçe eğilimleri gösterir; Brute Force karesel büyür. Atlanan noktalar sıfır olarak çizilmez.

## Deneylerin sınırlılıkları
Bu tablo tek sentetik dağılım kullanır (diğer dağılımlar deney_analizi.md dosyasındadır); tek makinedeki sonuçlar genellenemez. İşletim sistemi yükü ve Python çalışma zamanı ölçümleri etkiler. Hull örneklemesi tam kapsama kanıtı değildir. Bağımsız süreçler süre ve bellek güvenliğini artırırken ölçümler arasındaki sistem koşulları değişebilir. Pilot tahmini kesin bir süre garantisi değildir; her süreç ayrıca sonlandırılır.

## Sonuçların yorumlanması
Tablodaki medyanları aynı boyutta karşılaştırın; büyük girdilerde yalnızca tamamlanan deneylerden sonuç çıkarın. Süre sınırı veya pilot nedeniyle atlanma, algoritmanın yanlış olduğu anlamına gelmez.
