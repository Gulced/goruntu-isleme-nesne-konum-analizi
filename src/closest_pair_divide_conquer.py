"""İki boyutlu en yakın çift problemi için böl ve yönet çözümü."""

from math import hypot
from typing import Sequence

from .merge_sort import merge_sort

Point = tuple[float, float]
Result = tuple[tuple[Point, Point], float]
# Kimlik, koordinatları aynı olan noktaların da ayrı ele alınmasını sağlar.
IndexedPoint = tuple[float, float, int]


def _distance(a: IndexedPoint, b: IndexedPoint) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


def _solve(by_x: list[IndexedPoint], by_y: list[IndexedPoint],
           trace: list | None = None) -> tuple[IndexedPoint, IndexedPoint, float]:
    """X ve Y'ye göre sıralı listelerden alt problemin sonucunu bul.

    trace verilirse animasyon ve karşılaştırma sayımı için adımlar eklenir.
    """
    if len(by_x) <= 3:
        best_a, best_b = by_x[0], by_x[1]
        best_distance = _distance(best_a, best_b)
        for i in range(len(by_x) - 1):
            for j in range(i + 1, len(by_x)):
                distance = _distance(by_x[i], by_x[j])
                if trace is not None:
                    trace.append({"tip": "karsilastir", "a": by_x[i][:2], "b": by_x[j][:2]})
                if distance < best_distance:
                    best_a, best_b, best_distance = by_x[i], by_x[j], distance
        if trace is not None:
            trace.append({"tip": "taban", "a": best_a[:2], "b": best_b[:2], "d": best_distance,
                          "sol": by_x[0][0], "sag": by_x[-1][0]})
        return best_a, best_b, best_distance

    middle = len(by_x) // 2
    left_x, right_x = by_x[:middle], by_x[middle:]
    left_ids = {point[2] for point in left_x}
    # Tek geçişle Y sırasını koru; özyinelemede yeniden sıralama yapma.
    left_y, right_y = [], []
    for point in by_y:
        (left_y if point[2] in left_ids else right_y).append(point)

    if trace is not None:
        trace.append({"tip": "bol", "x": right_x[0][0], "sol": by_x[0][0], "sag": by_x[-1][0]})
    left_result = _solve(left_x, left_y, trace)
    right_result = _solve(right_x, right_y, trace)
    best_a, best_b, best_distance = min(left_result, right_result, key=lambda result: result[2])

    split_x = right_x[0][0]
    strip = [point for point in by_y if abs(point[0] - split_x) < best_distance]
    if trace is not None:
        trace.append({"tip": "serit", "x": split_x, "d": best_distance,
                      "a": best_a[:2], "b": best_b[:2], "noktalar": [p[:2] for p in strip]})
    # Geometrik paketleme sınırı: Y sırasındaki en fazla yedi sonraki nokta.
    for i, point in enumerate(strip):
        for j in range(i + 1, min(i + 8, len(strip))):
            other = strip[j]
            if other[1] - point[1] >= best_distance:
                break
            distance = _distance(point, other)
            if trace is not None:
                trace.append({"tip": "karsilastir", "a": point[:2], "b": other[:2]})
            if distance < best_distance:
                best_a, best_b, best_distance = point, other, distance
                if trace is not None:
                    trace.append({"tip": "daha_iyi", "a": point[:2], "b": other[:2], "d": distance})

    return best_a, best_b, best_distance


def closest_pair_divide_conquer(points: Sequence[Point], trace: list | None = None) -> Result:
    """En yakın nokta çiftini ve Öklid mesafesini döndür.

    En az iki nokta gereklidir. Eşit mesafelerde herhangi bir en yakın çift dönebilir.
    """
    if len(points) < 2:
        raise ValueError("En az iki nokta gereklidir.")

    indexed = [(point[0], point[1], i) for i, point in enumerate(points)]
    by_x = merge_sort(indexed, key=lambda point: (point[0], point[1], point[2]))
    # Aynı noktalar varsa sonuç sıfırdır; şerit hesabına gerek kalmaz.
    for i in range(1, len(by_x)):
        if by_x[i][:2] == by_x[i - 1][:2]:
            return (points[by_x[i - 1][2]], points[by_x[i][2]]), 0.0
    by_y = merge_sort(indexed, key=lambda point: (point[1], point[0], point[2]))
    a, b, distance = _solve(by_x, by_y, trace)
    return (points[a[2]], points[b[2]]), distance
