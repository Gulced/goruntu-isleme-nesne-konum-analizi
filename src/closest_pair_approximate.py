"""En yakın çift için Z-sırası (Morton eğrisi) tabanlı yaklaşık yöntem.

Noktalar, düzlemi kıvrılarak dolaşan bir eğri üzerindeki sıralarına göre dizilir.
Düzlemde yakın noktalar çoğunlukla bu sırada da yakındır; bu yüzden her nokta
yalnızca kendinden sonraki k komşuyla karşılaştırılır. Sonuç her zaman geçerli
bir çifttir ama en yakın çift olduğu GARANTİ DEĞİLDİR.
"""

from collections.abc import Sequence
from math import hypot

from .merge_sort import merge_sort

Point = tuple[float, float]
Result = tuple[tuple[Point, Point], float]
GRID = 65535  # Her eksen 16 bitlik ızgaraya ölçeklenir.


def _spread(value: int) -> int:
    """16 bitlik sayının bitlerinin arasına birer boş bit koy."""
    value = (value | (value << 8)) & 0x00FF00FF
    value = (value | (value << 4)) & 0x0F0F0F0F
    value = (value | (value << 2)) & 0x33333333
    return (value | (value << 1)) & 0x55555555


def closest_pair_approximate(points: Sequence[Point], k: int = 4) -> Result:
    """Yaklaşık en yakın çifti ve mesafesini O(n log n + nk) zamanda bul."""
    if len(points) < 2:
        raise ValueError("En az iki nokta gereklidir.")
    if k < 1:
        raise ValueError("Komşu sayısı en az 1 olmalıdır.")
    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)
    span = max(max(p[0] for p in points) - min_x, max(p[1] for p in points) - min_y)
    scale = GRID / span if span else 0

    def z_value(point: Point) -> int:
        return _spread(int((point[0] - min_x) * scale)) | (_spread(int((point[1] - min_y) * scale)) << 1)

    ordered = merge_sort(points, key=z_value)
    best_pair = (ordered[0], ordered[1])
    best = hypot(ordered[0][0] - ordered[1][0], ordered[0][1] - ordered[1][1])
    for i, a in enumerate(ordered):
        for b in ordered[i + 1:i + 1 + k]:
            distance = hypot(a[0] - b[0], a[1] - b[1])
            if distance < best:
                best_pair, best = (a, b), distance
    return best_pair, best
