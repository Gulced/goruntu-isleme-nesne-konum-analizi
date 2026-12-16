from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
import pytest

from src.closest_pair_brute_force import closest_pair_brute_force
from src.closest_pair_divide_conquer import closest_pair_divide_conquer
from src.image_processing import detect_object_centers, load_image
from src.main import analyze_image


ROOT = Path(__file__).resolve().parent.parent


def make_image():
    image = np.full((200, 300, 3), 255, dtype=np.uint8)
    cv2.rectangle(image, (30, 40), (70, 80), (0, 0, 0), -1)
    cv2.circle(image, (200, 130), 20, (0, 0, 100), -1)
    image[10, 10] = 0  # Tek piksellik gürültü filtrelenir.
    return image


def test_load_image(tmp_path):
    image = make_image()
    path = tmp_path / "input.png"
    assert cv2.imwrite(str(path), image)
    assert np.array_equal(load_image(path), image)


def test_centers_count_and_closest_pair():
    centers = detect_object_centers(make_image())
    assert set(centers) == {(50, 60), (200, 130)}
    assert closest_pair_brute_force(centers)[1] == pytest.approx(closest_pair_divide_conquer(centers)[1])


@pytest.mark.parametrize(("name", "count"), [("ornek1.png", 3), ("ornek2.png", 12), ("ornek3.png", 5)])
def test_example_images_and_saved_output(name, count, tmp_path):
    output = tmp_path / "result.png"
    actual_count, distance, result = analyze_image(ROOT / "data" / "images" / name, output, True)
    assert actual_count == count
    assert distance > 0
    assert result == output
    assert load_image(output).shape == load_image(ROOT / "data" / "images" / name).shape


def test_missing_and_invalid_image(tmp_path):
    with pytest.raises(ValueError, match="bulunamadı"):
        load_image(tmp_path / "missing.png")
    corrupt = tmp_path / "corrupt.png"
    corrupt.write_text("görüntü değil")
    with pytest.raises(ValueError, match="okunamadı"):
        load_image(corrupt)


@pytest.mark.parametrize("count", [0, 1])
def test_insufficient_objects(tmp_path, count):
    image = np.full((100, 100, 3), 255, dtype=np.uint8)
    if count:
        cv2.circle(image, (50, 50), 15, (0, 0, 0), -1)
    path = tmp_path / "input.png"
    assert cv2.imwrite(str(path), image)
    with pytest.raises(ValueError, match=f"{count} nesne tespit edildi"):
        analyze_image(path, tmp_path / "output.png")
    assert not (tmp_path / "output.png").exists()


def test_invalid_detection_arguments():
    with pytest.raises(ValueError, match="BGR"):
        detect_object_centers(np.array([], dtype=np.uint8))
    with pytest.raises(ValueError, match="negatif"):
        detect_object_centers(make_image(), min_area=-1)


def test_cli_invalid_path():
    result = subprocess.run([sys.executable, "-m", "src.main", "--image", "missing.png"],
                            cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    assert "Hata:" in result.stderr and "bulunamadı" in result.stderr
    assert "Traceback" not in result.stderr
