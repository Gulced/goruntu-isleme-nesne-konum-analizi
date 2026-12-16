"""Beyaz arka plan üzerindeki ayrık nesnelerin merkezlerini bulur."""

from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray

Image = NDArray[np.uint8]
Point = tuple[int, int]


def load_image(path: str | Path) -> Image:
    """Görüntüyü BGR biçiminde yükle; okunamayan dosya için hata ver."""
    image_path = Path(path)
    if not image_path.is_file():
        raise ValueError(f"Görüntü dosyası bulunamadı: {image_path}")
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Görüntü okunamadı veya desteklenmeyen biçimde: {image_path}")
    return image


def detect_object_centers(image: Image, min_area: float = 50.0,
                          exclude_border: bool = False) -> list[Point]:
    """Otsu eşikleme ve dış konturların momentleriyle nesne merkezlerini bul.

    Görüntüde beyaz arka plan, birbirine değmeyen ve arka plandan daha koyu
    nesneler varsayılır. min_area kontur alanı piksel kare cinsindendir.
    exclude_border verilirse kareye yarım giren (kenara değen) nesneler atlanır.
    """
    if image is None or image.size == 0 or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Geçerli bir BGR görüntüsü gereklidir.")
    if min_area < 0:
        raise ValueError("En küçük alan negatif olamaz.")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    centers = []
    for contour in contours:
        if cv2.contourArea(contour) < min_area:
            continue
        if exclude_border:
            x, y, w, h = cv2.boundingRect(contour)
            if x <= 0 or y <= 0 or x + w >= image.shape[1] or y + h >= image.shape[0]:
                continue
        moments = cv2.moments(contour)
        if moments["m00"] == 0:
            continue
        centers.append((round(moments["m10"] / moments["m00"]),
                        round(moments["m01"] / moments["m00"])))
    return centers
