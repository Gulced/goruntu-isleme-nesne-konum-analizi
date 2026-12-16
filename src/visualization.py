"""Analiz sonuçlarını görüntü üzerine çizer ve kaydeder."""

from pathlib import Path
from collections.abc import Sequence

import cv2

from .image_processing import Image, Point


def save_visualization(image: Image, centers: Sequence[Point], pair: tuple[Point, Point],
                       distance: float, hull: Sequence[Point], output_path: str | Path,
                       show_coordinates: bool = False, status: str = "Normal",
                       threshold: float = 100.0) -> Path:
    """Merkezleri, en yakın çifti ve sınırı bir kopya üzerinde göster."""
    result = image.copy()
    if len(hull) >= 3:
        for i, point in enumerate(hull):
            cv2.line(result, point, hull[(i + 1) % len(hull)], (0, 180, 0), 2)
    elif len(hull) == 2:
        cv2.line(result, hull[0], hull[1], (0, 180, 0), 2)
    cv2.line(result, pair[0], pair[1], (0, 0, 255), 2)
    for x, y in centers:
        cv2.circle(result, (x, y), 5, (255, 0, 0), -1)
        if show_coordinates:
            cv2.putText(result, f"({x}, {y})", (x + 6, y - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 0), 1, cv2.LINE_AA)
    text = f"Nesne: {len(centers)}  En yakin: {distance:.2f} px"
    cv2.putText(result, text, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (0, 0, 0), 2, cv2.LINE_AA)
    status_text = "Kritik Yakinlik" if status == "Kritik Yakınlık" else "Normal"
    color = (0, 0, 200) if status == "Kritik Yakınlık" else (0, 120, 0)
    cv2.putText(result, f"Durum: {status_text} (Esik: {threshold:g} px)", (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        saved = cv2.imwrite(str(path), result)
    except cv2.error as exc:
        raise ValueError(f"Sonuç görüntüsü kaydedilemedi: {path}") from exc
    if not saved:
        raise ValueError(f"Sonuç görüntüsü kaydedilemedi: {path}")
    return path
