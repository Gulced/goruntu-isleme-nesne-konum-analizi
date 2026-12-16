"""Tekrarlanabilir, süre sınırlı algoritma deneyleri.

Çalıştırma: python -m src.benchmark
Ölçülen her çağrı ayrı bir süreçte yürütülür; veri üretimi ölçüm dışındadır.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
from typing import Any

from .closest_pair_approximate import closest_pair_approximate
from .closest_pair_brute_force import closest_pair_brute_force
from .closest_pair_divide_conquer import closest_pair_divide_conquer
from .convex_hull import convex_hull
from .convex_hull_divide_conquer import convex_hull_divide_conquer
from .merge_sort import merge_sort

ROOT = Path(__file__).resolve().parent.parent
SIZES = (100, 1000, 5000, 10000, 50000)
SEED = 317
ALGORITHMS = {
    "Closest Pair - Brute Force": closest_pair_brute_force,
    "Closest Pair - Divide and Conquer": closest_pair_divide_conquer,
    "Closest Pair - Yaklasik (Z-sirasi)": closest_pair_approximate,
    "Convex Hull - Graham Scan": convex_hull,
    "Convex Hull - Divide and Conquer": convex_hull_divide_conquer,
    "Merge Sort": merge_sort,
}
FIELDS = ("algoritma", "nokta_sayisi", "tekrar_sayisi", "ortalama_s", "medyan_s", "std_s", "tepe_bellek_bayt", "optimale_uzaklik_yuzde", "dogruluk", "durum", "aciklama")


def generate_points(size: int) -> list[tuple[int, int]]:
    rng = random.Random(SEED + size)
    return [(rng.randrange(-1_000_000, 1_000_001), rng.randrange(-1_000_000, 1_000_001)) for _ in range(size)]


def cross(a: tuple[int, int], b: tuple[int, int], c: tuple[int, int]) -> int:
    return (b[0]-a[0]) * (c[1]-a[1]) - (b[1]-a[1]) * (c[0]-a[0])


def validate_result(name: str, points: list[tuple[int, int]], result: Any) -> bool:
    """Hull kapsaması en fazla 200 girdide örneklenir; diğer kontroller tamdır."""
    if name.startswith("Closest Pair"):
        pair, distance = result
        return (not (Counter(pair) - Counter(points)) and
                math.isclose(distance, math.dist(*pair), rel_tol=1e-12, abs_tol=1e-12))
    if name == "Merge Sort":
        return len(result) == len(points) and Counter(result) == Counter(points) and all(result[i-1] <= result[i] for i in range(1, len(result)))
    hull = result
    if len(hull) != len(set(hull)) or not set(hull) <= set(points):
        return False
    if len(hull) < 3:
        if not hull:
            return not points
        if len(hull) == 1:
            return all(p == hull[0] for p in points)
        a, b = hull
        return all(cross(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]) for p in points)
    if not all(cross(hull[i-2], hull[i-1], hull[i]) > 0 for i in range(len(hull))):
        return False
    sample = points if len(points) <= 200 else random.Random(SEED).sample(points, 200)
    return all(cross(hull[i], hull[(i+1) % len(hull)], p) >= 0 for i in range(len(hull)) for p in sample)


def worker(name: str, size: int, mode: str) -> dict[str, Any]:
    points = generate_points(size)
    function = ALGORITHMS[name]
    if mode == "time":
        start = time.perf_counter()
        result = function(points)
        elapsed = time.perf_counter() - start
        output = {"seconds": elapsed}
    else:
        tracemalloc.start()
        result = function(points)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        output = {"peak_bytes": peak}
    output["valid"] = validate_result(name, points, result)
    if name.startswith("Closest Pair"):
        output["distance"] = result[1]
    if name.startswith("Convex Hull"):
        output["hull"] = result
    return output


def run_worker(name: str, size: int, mode: str, timeout: float) -> dict[str, Any]:
    command = [sys.executable, "-m", "src.benchmark", "--worker", name, str(size), mode]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=True)
    return json.loads(result.stdout)


def run_benchmarks(sizes: tuple[int, ...] = SIZES, repeats: int = 5,
                   timeout: float = 5.0, brute_limit: int = 5000,
                   max_estimated_seconds: float = 8.0) -> list[dict[str, Any]]:
    """Pilotla tahmin et, çağrıları ayrı süreçlerde zaman aşımıyla sınırla."""
    if repeats < 1 or timeout <= 0 or max_estimated_seconds <= 0 or any(n < 2 for n in sizes):
        raise ValueError("Boyutlar en az iki, tekrar sayısı ve süre sınırları pozitif olmalıdır.")
    rows = []
    effective_brute_limit = brute_limit
    for size in sizes:
        print(f"{size} nokta ölçülüyor...", flush=True)
        size_rows = []
        for name in ALGORITHMS:
            row = dict.fromkeys(FIELDS, "")
            row.update(algoritma=name, nokta_sayisi=size, tekrar_sayisi=0, durum="atlandi", dogruluk="kontrol edilmedi")
            if name.endswith("Brute Force") and size > effective_brute_limit:
                row["aciklama"] = f"Brute Force üst sınırı: {effective_brute_limit}"
                size_rows.append(row)
                continue
            try:
                pilot = run_worker(name, size, "time", timeout)
                # Pilot bağımsız bir çalışmadır, ölçüm tekrarlarına dahil edilmez.
                if pilot["seconds"] * repeats > max_estimated_seconds:
                    if name.endswith("Brute Force"):
                        effective_brute_limit = min(effective_brute_limit, size - 1)
                    row["aciklama"] = f"Pilot tahmini {pilot['seconds'] * repeats:.2f} s; sınır {max_estimated_seconds:.2f} s"
                    size_rows.append(row)
                    continue
                samples = [run_worker(name, size, "time", timeout) for _ in range(repeats)]
                times = [sample["seconds"] for sample in samples]
                valid = pilot["valid"] and all(sample["valid"] for sample in samples)
                row.update(tekrar_sayisi=repeats, ortalama_s=statistics.mean(times), medyan_s=statistics.median(times),
                           std_s=statistics.stdev(times) if len(times) > 1 else 0.0,
                           dogruluk="gecti" if valid else "basarisiz", durum="kismi")
                if "hull" in pilot:
                    row["_hull"] = pilot["hull"]
                if "distance" in pilot:
                    row["_distance"] = pilot["distance"]
                memory = run_worker(name, size, "memory", timeout)
                row["tepe_bellek_bayt"] = memory["peak_bytes"]
                if not memory["valid"]:
                    row["dogruluk"] = "basarisiz"
                row["durum"] = "tamamlandi"
            except subprocess.TimeoutExpired:
                if name.endswith("Brute Force") and row["durum"] == "atlandi":
                    effective_brute_limit = min(effective_brute_limit, size - 1)
                row["aciklama"] = f"{'Bellek ölçümü' if row['durum'] == 'kismi' else 'İşlem'} {timeout:g} s süre sınırını aştı"
            except (subprocess.CalledProcessError, json.JSONDecodeError) as exc:
                row["durum"] = "hata"
                row["aciklama"] = str(exc)
            size_rows.append(row)
        brute, divide, approximate = size_rows[:3]
        exact = brute.get("_distance", divide.get("_distance"))
        if exact is not None and "_distance" in approximate:
            approximate["optimale_uzaklik_yuzde"] = 100 * (approximate["_distance"] / exact - 1) if exact else 0.0
        hulls = [r.get("_hull") for r in size_rows if r["algoritma"].startswith("Convex Hull")]
        if None not in hulls and hulls[0] != hulls[1]:
            for r in size_rows:
                if r["algoritma"].startswith("Convex Hull"):
                    r["dogruluk"], r["aciklama"] = "basarisiz", "Iki sinir algoritmasi uyusmuyor"
        if "_distance" in brute and "_distance" in divide:
            if not math.isclose(brute["_distance"], divide["_distance"], rel_tol=1e-12, abs_tol=1e-12):
                brute["dogruluk"] = divide["dogruluk"] = "basarisiz"
                brute["aciklama"] = divide["aciklama"] = "En yakın mesafeler uyuşmuyor"
            else:
                for compared in (brute, divide):
                    compared["aciklama"] = "; ".join(filter(None, (compared["aciklama"], "Mesafeler karşılaştırıldı")))
        elif "_distance" in divide:
            divide["dogruluk"] = "kismi"
            divide["aciklama"] = "Çift geçerli; Brute Force ile karşılaştırılamadı"
        rows.extend(size_rows)
    return rows


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


LABELS = {
    "Closest Pair - Brute Force": "En yakın çift: Brute Force",
    "Closest Pair - Divide and Conquer": "En yakın çift: Böl ve Yönet",
    "Closest Pair - Yaklasik (Z-sirasi)": "En yakın çift: Yaklaşık (Z-sırası)",
    "Convex Hull - Graham Scan": "Dışbükey sınır: Graham Scan",
    "Convex Hull - Divide and Conquer": "Dışbükey sınır: Böl ve Yönet",
    "Merge Sort": "Merge Sort",
}


def create_plots(rows: list[dict[str, Any]], output: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    output.mkdir(parents=True, exist_ok=True)
    plots = [("closest_pair_sure.png", [n for n in ALGORITHMS if n.startswith("Closest")], "medyan_s", "Medyan süre (s)", "En yakın çift çalışma süresi"),
             ("algoritmalar_sure.png", list(ALGORITHMS), "medyan_s", "Medyan süre (s)", "Algoritmaların çalışma süresi"),
             ("algoritmalar_bellek.png", list(ALGORITHMS), "tepe_bellek_bayt", "Tepe Python tahsisi (MiB)", "Algoritmaların bellek kullanımı")]
    for filename, names, field, ylabel, title in plots:
        fig, ax = plt.subplots(figsize=(9, 5.5))
        for name in names:
            selected = [r for r in rows if r["algoritma"] == name and r[field] != ""]
            selected.sort(key=lambda r: r["nokta_sayisi"])
            if selected:
                values = [r[field] / (1024 ** 2) if field == "tepe_bellek_bayt" else r[field] for r in selected]
                ax.plot([r["nokta_sayisi"] for r in selected], values, marker="o", label=LABELS[name])
        ax.set(xlabel="Nokta sayısı", ylabel=ylabel, title=title, xscale="log", yscale="log")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize="small")
        fig.tight_layout()
        fig.savefig(output / filename, dpi=150)
        plt.close(fig)


def write_report(rows: list[dict[str, Any]], path: Path, repeats: int, timeout: float, max_estimated_seconds: float) -> None:
    import matplotlib
    import numpy
    import cv2
    sizes = sorted({r["nokta_sayisi"] for r in rows})
    lines = ["# Performans Analizi", "", "## Deney ortamı", f"- Platform: {platform.platform()}; işlemci: {platform.processor() or 'belirtilmemiş'}", f"- Python {platform.python_version()}, NumPy {numpy.__version__}, OpenCV {cv2.__version__}, Matplotlib {matplotlib.__version__}.",
             "", "## Kullanılan veri büyüklükleri", f"{', '.join(map(str, sizes))} nokta.",
             "", "## Veri üretim yöntemi", f"Her boyutta seed {SEED} + nokta sayısı ile bağımsız yerel rastgele üreteç; x ve y [-1.000.000, 1.000.000] aralığında tamsayıdır. Her algoritma aynı boyut için aynı noktaları kullanır.",
             "", "## Big-O zaman ve bellek karmaşıklıkları", "| Algoritma | Zaman | Ek bellek |", "|---|---|---|", "| Closest Pair Brute Force | O(n²) | O(1) |", "| Closest Pair Divide and Conquer | O(n log n) | O(n) |", "| Closest Pair Yaklaşık (Z-sırası, k=4) | O(n log n + nk) | O(n) |", "| Convex Hull Divide and Conquer | O(n log n) | O(n) |", "| Convex Hull Graham Scan | O(n log n) | O(n) |", "| Merge Sort | O(n log n) | O(n) |",
             "", "## Ölçüm yöntemi", f"Her boyut ve algoritma için bağımsız pilotun ardından {repeats} ayrı süre ölçümü yapılır; ortalama, medyan ve örnek standart sapması kaydedilir. perf_counter yalnızca algoritma çağrısını ölçer; veri üretimi ve doğrulama hariçtir. tracemalloc ayrı bir çağrıda başlatılır, tepe Python tahsisi ölçülür. Her çağrının süreç sınırı {timeout:g} saniyedir; pilotun tekrarlar için öngördüğü toplam {max_estimated_seconds:g} saniyeyi aşarsa deney atlanır. Brute Force dahil bütün boyutlar ölçülür. Bellek çağrısı da süre sınırına tabidir; bu çağrı atlanırsa tamamlanan süre ölçümleri kısmi olarak korunur.",
             "", "## Çalışma süresi karşılaştırmaları", "| Algoritma | Nokta | Tekrar | Ortalama (s) | Medyan (s) | Std. sapma (s) | Optimale uzaklık (%) | Durum |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        fmt = lambda v: f"{v:.6f}" if isinstance(v, (int, float)) else "—"
        lines.append(f"| {r['algoritma']} | {r['nokta_sayisi']} | {r['tekrar_sayisi']} | {fmt(r['ortalama_s'])} | {fmt(r['medyan_s'])} | {fmt(r['std_s'])} | {fmt(r['optimale_uzaklik_yuzde'])} | {r['durum']} {r['aciklama']} |")
    lines += ["", "## Bellek kullanımı", "Süre sınırına takılan bellek ölçümlerinin CSV alanı boş bırakılır; tamamlanan süreler kısmi olarak korunur. Süre sınırı, veri üretimi ve doğrulama dahil bütün çalışan sürecin duvar saatini kapsar. Tepe değerleri CSV ve bellek grafiğindedir. tracemalloc yalnızca Python tarafından izlenen tahsisleri gösterir; toplam süreç veya sistem belleği değildir. Girdi üretimi izleme başlamadan yapılır; sonuç ve algoritmanın geçici tahsisleri dahildir. Ölçüm ve teorik ek bellek farklı kavramlardır.",
              "", "## Doğruluk ve çözüm kalitesi", "Merge Sort çıktısının sırası ve çokluğu tam kontrol edilir. Hull köşelerinin girişte bulunması ve kesin dışbükeyliği tam; kapsama ise 200'e kadar deterministik örnek üzerinde kontrol edilir. İki Closest Pair tamamlandığında minimum mesafeler karşılaştırılır; farklı eşit mesafeli çiftler kabul edilir. Brute Force atlandığında Divide and Conquer için yalnızca dönen çiftin geçerliliği ve mesafesi kontrol edilir; bu minimumluğu kanıtlamaz. Graham Scan ve Divide and Conquer sınır köşeleri birebir karşılaştırılır. Yaklaşık yöntemin çözüm kalitesi, bulduğu mesafenin kesin en küçük mesafeden yüzde sapmasıyla ölçülür.",
              "", "## Ölçeklenebilirlik", "Zaman ve bellek grafikleri boyut büyüdükçe eğilimleri gösterir; Brute Force karesel büyür. Atlanan noktalar sıfır olarak çizilmez.",
              "", "## Deneylerin sınırlılıkları", "Bu tablo tek sentetik dağılım kullanır (diğer dağılımlar deney_analizi.md dosyasındadır); tek makinedeki sonuçlar genellenemez. İşletim sistemi yükü ve Python çalışma zamanı ölçümleri etkiler. Hull örneklemesi tam kapsama kanıtı değildir. Bağımsız süreçler süre ve bellek güvenliğini artırırken ölçümler arasındaki sistem koşulları değişebilir. Pilot tahmini kesin bir süre garantisi değildir; her süreç ayrıca sonlandırılır.",
              "", "## Sonuçların yorumlanması", "Tablodaki medyanları aynı boyutta karşılaştırın; büyük girdilerde yalnızca tamamlanan deneylerden sonuç çıkarın. Süre sınırı veya pilot nedeniyle atlanma, algoritmanın yanlış olduğu anlamına gelmez.", ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", nargs=3, metavar=("ALGORITHM", "SIZE", "MODE"))
    args = parser.parse_args()
    if args.worker:
        name, size, mode = args.worker
        print(json.dumps(worker(name, int(size), mode)))
        return
    rows = run_benchmarks(timeout=1800.0, brute_limit=50000, max_estimated_seconds=1500.0)
    write_csv(rows, ROOT / "data/results/benchmark_results.csv")
    create_plots(rows, ROOT / "data/results")
    write_report(rows, ROOT / "reports/performance_analysis.md", 5, 1800.0, 1500.0)
    print("Deney sonuçları ve rapor kaydedildi.")


if __name__ == "__main__":
    main()
