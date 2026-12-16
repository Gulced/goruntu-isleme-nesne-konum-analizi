"""Sabit, üstten görünüşlü sentetik parça senaryolarını üretir."""

from pathlib import Path

import cv2
import numpy as np

# 600x400 görüntü; yarıçap 18, tüm parçalar birbirinden ayrıdır.
SCENARIOS = {
    "uretim_normal.png": [(100, 100), (260, 100), (100, 260), (260, 260)],
    "uretim_kritik.png": [(100, 100), (160, 100), (100, 260), (260, 260)],
    "uretim_genis.png": [(60, 60), (540, 60), (540, 340), (60, 340)],
}


def generate_scenarios(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for filename, centers in SCENARIOS.items():
        image = np.full((400, 600, 3), 255, dtype=np.uint8)
        for center in centers:
            cv2.circle(image, center, 18, (45, 45, 45), -1)
        if not cv2.imwrite(str(directory / filename), image):
            raise OSError(f"Görüntü kaydedilemedi: {directory / filename}")


if __name__ == "__main__":
    generate_scenarios(Path(__file__).resolve().parent.parent / "data" / "images")
