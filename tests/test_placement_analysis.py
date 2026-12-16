import json
from pathlib import Path
import subprocess
import sys

import pytest

from src.generate_production_scenarios import SCENARIOS, generate_scenarios
from src.main import analyze_image
from src.placement_analysis import distribution_percentage, polygon_area, proximity_status, validate_threshold


@pytest.mark.parametrize(("distance", "status"), [(99, "Kritik Yakınlık"), (100, "Normal"), (101, "Normal")])
def test_threshold_boundary(distance, status):
    assert proximity_status(distance, 100) == status


@pytest.mark.parametrize("threshold", [-1, float("nan"), float("inf"), -float("inf"), "abc", None])
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError, match="Eşik"):
        validate_threshold(threshold)


@pytest.mark.parametrize(("points", "expected"), [
    ([], 0), ([(1, 2)], 0), ([(0, 0), (2, 2)], 0),
    ([(0, 0), (1, 1), (2, 2)], 0),
    ([(0, 0), (4, 0), (4, 3), (0, 3)], 12),
    ([(0, 3), (4, 3), (4, 0), (0, 0)], 12),
    ([(0, 0), (4, 0), (0, 3)], 6),
])
def test_polygon_area(points, expected):
    assert polygon_area(points) == expected


def test_distribution_percentage():
    assert distribution_percentage(50, 10, 20) == 25
    with pytest.raises(ValueError):
        distribution_percentage(1, 0, 20)


@pytest.mark.parametrize(("filename", "distance", "status", "area", "percentage"), [
    ("uretim_normal.png", 160, "Normal", 25600, 100 * 25600 / 240000),
    ("uretim_kritik.png", 60, "Kritik Yakınlık", 17600, 100 * 17600 / 240000),
    ("uretim_genis.png", 280, "Normal", 134400, 56),
])
def test_scenario_report(tmp_path, filename, distance, status, area, percentage):
    images = tmp_path / "images"
    generate_scenarios(images)
    output = tmp_path / "results" / "output.png"
    count, actual_distance, path = analyze_image(images / filename, output)
    report_path = output.parent / f"{Path(filename).stem}_rapor.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert path.is_file() and count == report["object_count"] == 4
    assert report["image_name"] == filename
    assert report["image_dimensions"] == {"width": 600, "height": 400}
    assert {tuple(p) for p in report["centers"]} == set(SCENARIOS[filename])
    assert all(tuple(p) in SCENARIOS[filename] for p in report["closest_pair"])
    assert actual_distance == report["minimum_center_distance_px"] == pytest.approx(distance)
    assert report["threshold_px"] == 100
    assert report["proximity_status"] == status
    assert report["convex_hull_area_px2"] == area
    assert report["distribution_area_percentage"] == pytest.approx(percentage)


@pytest.mark.parametrize("threshold", ["-1", "nan", "inf", "not-a-number"])
def test_invalid_cli_threshold(tmp_path, threshold):
    root = Path(__file__).resolve().parent.parent
    result = subprocess.run([sys.executable, "-m", "src.main", "--image", "unused.png", "--threshold", threshold],
                            cwd=root, capture_output=True, text=True)
    assert result.returncode != 0
    assert "Traceback" not in result.stderr


def test_custom_threshold(tmp_path):
    generate_scenarios(tmp_path)
    image = tmp_path / "uretim_normal.png"
    analyze_image(image, tmp_path / "result.png", threshold=200)
    report = json.loads((tmp_path / "uretim_normal_rapor.json").read_text())
    assert report["proximity_status"] == "Kritik Yakınlık"
    assert report["threshold_px"] == 200
