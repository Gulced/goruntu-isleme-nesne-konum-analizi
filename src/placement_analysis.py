"""Merkezler arası yakınlık ve dışbükey dağılım alanı hesapları."""

import math
from collections.abc import Sequence

from .image_processing import Point


def validate_threshold(threshold: float) -> float:
    """Sonlu ve negatif olmayan bir piksel eşiğini doğrula."""
    try:
        value = float(threshold)
    except (TypeError, ValueError) as exc:
        raise ValueError("Eşik sonlu ve negatif olmayan bir sayı olmalıdır.") from exc
    if not math.isfinite(value) or value < 0:
        raise ValueError("Eşik sonlu ve negatif olmayan bir sayı olmalıdır.")
    return value


def proximity_status(distance: float, threshold: float) -> str:
    """Eşikten küçük mesafeleri kritik, eşit veya büyükleri normal say."""
    return "Kritik Yakınlık" if distance < validate_threshold(threshold) else "Normal"


def polygon_area(hull: Sequence[Point]) -> float:
    """Sıralı sınır noktalarının shoelace yöntemiyle alanı (piksel²)."""
    if len(hull) < 3:
        return 0.0
    twice_area = sum(hull[i][0] * hull[(i + 1) % len(hull)][1]
                     - hull[(i + 1) % len(hull)][0] * hull[i][1]
                     for i in range(len(hull)))
    return abs(twice_area) / 2


def distribution_percentage(area: float, width: int, height: int) -> float:
    if width <= 0 or height <= 0:
        raise ValueError("Görüntü boyutları pozitif olmalıdır.")
    return 100.0 * area / (width * height)
