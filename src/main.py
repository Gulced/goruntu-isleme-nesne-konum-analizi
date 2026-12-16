"""Nesne merkezlerini analiz eden komut satırı uygulaması."""

import argparse
import json
import math
from pathlib import Path

from .closest_pair_brute_force import closest_pair_brute_force
from .closest_pair_divide_conquer import closest_pair_divide_conquer
from .convex_hull import convex_hull
from .image_processing import detect_object_centers, load_image
from .merge_sort import merge_sort
from .placement_analysis import distribution_percentage, polygon_area, proximity_status, validate_threshold
from .visualization import save_visualization


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def analyze_image(image_path: str | Path, output_path: str | Path | None = None,
                  show_coordinates: bool = False, threshold: float = 100.0) -> tuple[int, float, Path]:
    """Görüntüyü analiz et ve sonuç dosyasının yolunu döndür."""
    threshold = validate_threshold(threshold)
    image = load_image(image_path)
    centers = merge_sort(detect_object_centers(image))
    if len(centers) < 2:
        raise ValueError(f"En az iki nesne gerekli; {len(centers)} nesne tespit edildi.")
    pair, brute_distance = closest_pair_brute_force(centers)
    _, divide_distance = closest_pair_divide_conquer(centers)
    if not math.isclose(brute_distance, divide_distance, rel_tol=1e-12, abs_tol=1e-12):
        raise RuntimeError("En yakın çift algoritmalarının mesafeleri uyuşmuyor.")
    hull = convex_hull(centers)
    if output_path is None:
        output_path = PROJECT_ROOT / "data" / "results" / f"{Path(image_path).stem}_sonuc.png"
    status = proximity_status(brute_distance, threshold)
    area = polygon_area(hull)
    height, width = image.shape[:2]
    percentage = distribution_percentage(area, width, height)
    output = save_visualization(image, centers, pair, brute_distance, hull, output_path,
                                show_coordinates, status, threshold)
    report = {
        "image_name": Path(image_path).name,
        "image_dimensions": {"width": width, "height": height},
        "object_count": len(centers),
        "centers": centers,
        "closest_pair": pair,
        "minimum_center_distance_px": brute_distance,
        "threshold_px": threshold,
        "proximity_status": status,
        "convex_hull_area_px2": area,
        "distribution_area_percentage": percentage,
    }
    report_path = output.with_name(f"{Path(image_path).stem}_rapor.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(centers), brute_distance, output


def main() -> int:
    parser = argparse.ArgumentParser(description="Görüntüdeki nesnelerin konumlarını analiz eder.")
    parser.add_argument("--image", required=True, help="Giriş görüntüsünün yolu")
    parser.add_argument("--show-coordinates", action="store_true", help="Merkez koordinatlarını görüntüye yaz")
    parser.add_argument("--threshold", type=float, default=100.0, help="Minimum merkez mesafesi eşiği (piksel; varsayılan: 100)")
    args = parser.parse_args()
    try:
        count, distance, output = analyze_image(args.image, show_coordinates=args.show_coordinates, threshold=args.threshold)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"Hata: {exc}\n")
    print(f"Nesne sayısı: {count}\nEn yakın merkez mesafesi: {distance:.2f} piksel\n"
          f"Durum: {proximity_status(distance, args.threshold)}\nSonuç: {output}\n"
          f"JSON: {output.with_name(f'{Path(args.image).stem}_rapor.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
