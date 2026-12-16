"""Böl ve yönet ile iki boyutlu noktaların dışbükey sınırı."""

from collections.abc import Sequence

from .merge_sort import merge_sort

Point = tuple[float, float]


def _cross(origin: Point, a: Point, b: Point) -> float:
    """Pozitif değer sola, negatif değer sağa dönüşü gösterir."""
    return (a[0] - origin[0]) * (b[1] - origin[1]) - (a[1] - origin[1]) * (b[0] - origin[0])


def _chain(ordered: list[Point]) -> list[Point]:
    """Sıralı noktalardan yalnızca sola dönen zinciri bırak (doğrusal zaman)."""
    chain: list[Point] = []
    for point in ordered:
        while len(chain) >= 2 and _cross(chain[-2], chain[-1], point) <= 0:
            chain.pop()
        chain.append(point)
    return chain


def _solve(points: list[Point], trace: list | None) -> tuple[list[Point], list[Point]]:
    """(x, y) sırasındaki noktaların alt ve üst zincirini döndür."""
    if len(points) <= 3:
        lower, upper = _chain(points), _chain(points[::-1])
    else:
        middle = len(points) // 2
        left_lower, left_upper = _solve(points[:middle], trace)
        right_lower, right_upper = _solve(points[middle:], trace)
        # Birleştirme: ortak teğetler, zincirlerin ardışık taranmasıyla bulunur.
        lower = _chain(left_lower + right_lower)
        upper = _chain(right_upper + left_upper)
    if trace is not None:
        trace.append({"tip": "taban" if len(points) <= 3 else "birlestir",
                      "sol": points[0][0], "sag": points[-1][0],
                      "sinir": lower[:-1] + upper[:-1]})
    return lower, upper


def convex_hull_divide_conquer(points: Sequence[Point], trace: list | None = None) -> list[Point]:
    """Sınır köşelerini saat yönünün tersinde, en alt noktadan başlayarak döndür.

    Çıktı biçimi Graham Scan ile aynıdır. trace verilirse animasyon için alt
    problem sonuçları bu listeye eklenir.
    """
    unique = list(set(points))
    if len(unique) <= 1:
        return unique
    ordered = merge_sort(unique)
    lower, upper = _solve(ordered, trace)
    hull = lower[:-1] + upper[:-1]
    start = min(range(len(hull)), key=lambda i: (hull[i][1], hull[i][0]))
    return hull[start:] + hull[:start]
