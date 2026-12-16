"""İki boyutlu noktalar için bütün çiftleri inceleyen çözüm."""

from math import hypot
from typing import Sequence

Point = tuple[float, float]
Result = tuple[tuple[Point, Point], float]


def closest_pair_brute_force(points: Sequence[Point]) -> Result:
    """En yakın nokta çiftini ve Öklid mesafesini döndür.

    En az iki nokta gereklidir. Eşit mesafelerde ilk bulunan çift döner.
    """
    if len(points) < 2:
        raise ValueError("En az iki nokta gereklidir.")

    best_pair = (points[0], points[1])
    best_distance = hypot(points[0][0] - points[1][0], points[0][1] - points[1][1])

    for i in range(len(points) - 1):
        for j in range(i + 1, len(points)):
            distance = hypot(points[i][0] - points[j][0], points[i][1] - points[j][1])
            if distance < best_distance:
                best_pair = (points[i], points[j])
                best_distance = distance

    return best_pair, best_distance
