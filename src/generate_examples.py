"""Sabit şekillerle örnek görüntüleri yeniden üret: python -m src.generate_examples"""

from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    directory = Path(__file__).resolve().parent.parent / "data" / "images"
    directory.mkdir(parents=True, exist_ok=True)
    images = [np.full((400, 600, 3), 255, dtype=np.uint8) for _ in range(3)]
    cv2.circle(images[0], (110, 130), 35, (30, 30, 30), -1)
    cv2.rectangle(images[0], (250, 80), (330, 160), (80, 40, 20), -1)
    cv2.circle(images[0], (440, 280), 45, (0, 0, 170), -1)
    for y in (80, 200, 320):
        for x in (80, 220, 360, 500):
            cv2.circle(images[1], (x, y), 24, (50, 50, 50), -1)
    cv2.rectangle(images[2], (45, 65), (115, 125), (0, 70, 160), -1)
    cv2.circle(images[2], (270, 85), 18, (130, 30, 30), -1)
    cv2.ellipse(images[2], (470, 110), (55, 30), 0, 0, 360, (20, 110, 20), -1)
    cv2.rectangle(images[2], (150, 240), (270, 320), (45, 45, 45), -1)
    cv2.circle(images[2], (420, 285), 50, (90, 20, 110), -1)
    for index, image in enumerate(images, 1):
        path = directory / f"ornek{index}.png"
        if not cv2.imwrite(str(path), image):
            raise OSError(f"Görüntü kaydedilemedi: {path}")
        print(path)


if __name__ == "__main__":
    main()
