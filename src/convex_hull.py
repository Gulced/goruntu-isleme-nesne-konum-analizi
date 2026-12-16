"""Graham Scan ile iki boyutlu noktaların dışbükey sınırı."""

from collections.abc import Sequence
from functools import cmp_to_key

from .merge_sort import merge_sort

Point = tuple[float, float]


def _cross(origin: Point, a: Point, b: Point) -> float:
    """Pozitif değer sola, negatif değer sağa dönüşü gösterir."""
    return (a[0] - origin[0]) * (b[1] - origin[1]) - (a[1] - origin[1]) * (b[0] - origin[0])


def convex_hull(points: Sequence[Point], trace: list | None = None) -> list[Point]:
    """Sınır köşelerini saat yönünün tersinde, en alt noktadan başlayarak döndür.

    Aynı koordinatlar tek kez alınır. Kenar üzerindeki ara noktalar çıkarılır;
    tüm noktalar doğrusal ise yalnızca iki uç nokta döner.
    """
    unique = set(points)
    if len(unique) <= 1:
        return list(unique)

    pivot = min(unique, key=lambda point: (point[1], point[0]))

    def compare(a: Point, b: Point) -> int:
        turn = _cross(pivot, a, b)
        if turn != 0:
            return -1 if turn > 0 else 1
        distance_a = (a[0] - pivot[0]) ** 2 + (a[1] - pivot[1]) ** 2
        distance_b = (b[0] - pivot[0]) ** 2 + (b[1] - pivot[1]) ** 2
        return (distance_a > distance_b) - (distance_a < distance_b)

    ordered = merge_sort([point for point in unique if point != pivot], key=cmp_to_key(compare))
    hull = [pivot]
    for point in ordered:
        while len(hull) >= 2 and _cross(hull[-2], hull[-1], point) <= 0:
            hull.pop()
        hull.append(point)
        if trace is not None:
            trace.append({"tip": "yigin", "nokta": point, "sinir": list(hull)})
    return hull
