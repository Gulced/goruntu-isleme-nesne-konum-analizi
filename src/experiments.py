"""Ek deneyler: farklı dağılımlar, yaklaşık yöntemin k ödünleşimi, işlem sayıları.

Çalıştırma: python -m src.experiments
"""

import csv
import math
import random
import statistics
import time
from pathlib import Path

from .closest_pair_approximate import closest_pair_approximate
from .closest_pair_brute_force import closest_pair_brute_force
from .closest_pair_divide_conquer import closest_pair_divide_conquer
from .convex_hull import convex_hull
from .convex_hull_divide_conquer import convex_hull_divide_conquer
from .merge_sort import merge_sort

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "data" / "results"
SPAN = 1_000_000
SIZES = (100, 1000, 5000, 10000, 50000)


def uniform(n, rng):
    return [(rng.randint(-SPAN, SPAN), rng.randint(-SPAN, SPAN)) for _ in range(n)]


def clustered(n, rng):
    hubs = uniform(8, rng)
    return [(int(rng.gauss(hx, SPAN / 40)), int(rng.gauss(hy, SPAN / 40)))
            for hx, hy in (rng.choice(hubs) for _ in range(n))]


def narrow_strip(n, rng):
    """X aralığı çok dar: böl ve yönet şeridi için zorlayıcı."""
    return [(rng.randint(-50, 50), rng.randint(-SPAN, SPAN)) for _ in range(n)]


def circle(n, rng):
    """Bütün noktalar sınırda: dışbükey sınır için en kötü durum."""
    return [(round(SPAN * math.cos(a)), round(SPAN * math.sin(a)))
            for a in (rng.random() * math.tau for _ in range(n))]


DISTRIBUTIONS = {"Düzgün": uniform, "Kümelenmiş": clustered, "Dar şerit": narrow_strip, "Çember": circle}


def timed(function, points):
    """Üç tekrarın medyan süresi ve son sonuç."""
    samples = []
    for _ in range(3):
        start = time.perf_counter()
        result = function(points)
        samples.append(time.perf_counter() - start)
    return statistics.median(samples), result


def distribution_experiment():
    rows = []
    for label, generator in DISTRIBUTIONS.items():
        for n in SIZES:
            points = generator(n, random.Random(317 + n))
            dc_time, (_, exact) = timed(closest_pair_divide_conquer, points)
            ap_time, (_, approx) = timed(closest_pair_approximate, points)
            graham_time, graham = timed(convex_hull, points)
            hull_time, hull = timed(convex_hull_divide_conquer, points)
            # Kesin mesafe 5.000'e kadar Brute Force ile ayrıca doğrulanır.
            verified = closest_pair_brute_force(points)[1] == exact if n <= 5000 else None
            if verified is False or graham != hull:
                raise RuntimeError(f"Uyuşmazlık: {label}, {n}")
            rows.append({"dagilim": label, "n": n, "cp_bol_yonet_s": dc_time, "cp_yaklasik_s": ap_time,
                         "yaklasik_hata_yuzde": 100 * (approx / exact - 1) if exact else (0.0 if approx == 0 else math.inf),
                         "graham_s": graham_time, "hull_bol_yonet_s": hull_time,
                         "sinir_kose_sayisi": len(hull)})
            print(label, n, flush=True)
    return rows


def x_order_approximate(points, k):
    """Karşılaştırma tabanı: Z-sırası yerine yalnızca x sırası."""
    ordered = merge_sort(points)
    return min(math.dist(a, b) for i, a in enumerate(ordered) for b in ordered[i + 1:i + 1 + k])


def tradeoff_experiment(n=2000, seeds=100):
    rows = []
    cases = []
    for seed in range(seeds):
        generator = uniform if seed % 2 == 0 else clustered
        points = generator(n, random.Random(seed))
        cases.append((points, closest_pair_divide_conquer(points)[1]))
    methods = {"Z-sırası": lambda p, k: closest_pair_approximate(p, k)[1], "x sırası": x_order_approximate}
    for method, function in methods.items():
        for k in (1, 2, 4, 8, 16, 32):
            errors, times = [], []
            for points, exact in cases:
                start = time.perf_counter()
                distance = function(points, k)
                times.append(time.perf_counter() - start)
                errors.append(100 * (distance / exact - 1) if exact else 0.0)
            rows.append({"yontem": method, "k": k, "deneme": seeds,
                         "tam_isabet_yuzde": 100 * sum(e < 1e-9 for e in errors) / seeds,
                         "ortalama_hata_yuzde": statistics.mean(errors), "en_buyuk_hata_yuzde": max(errors),
                         "medyan_s": statistics.median(times)})
            print(method, k, flush=True)
    return rows


def operation_experiment():
    """Teorik büyümeyi makineden bağımsız olarak mesafe hesabı sayısıyla ölç."""
    rows = []
    for n in SIZES:
        points = uniform(n, random.Random(317 + n))
        trace: list = []
        closest_pair_divide_conquer(points, trace)
        count = sum(e["tip"] == "karsilastir" for e in trace)
        rows.append({"n": n, "brute_force_mesafe_hesabi": n * (n - 1) // 2, "bol_yonet_mesafe_hesabi": count,
                     "n_log2_n": round(n * math.log2(n)), "oran_hesap_bolu_nlogn": count / (n * math.log2(n))})
    return rows


def write_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plots(distribution, tradeoff, operations):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def finish(figure, name):
        figure.tight_layout()
        figure.savefig(RESULTS / name, dpi=160)
        plt.close(figure)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for label in DISTRIBUTIONS:
        selected = [r for r in distribution if r["dagilim"] == label]
        axes[0].plot([r["n"] for r in selected], [r["cp_bol_yonet_s"] for r in selected], marker="o", label=label)
        axes[1].plot([r["n"] for r in selected], [r["hull_bol_yonet_s"] for r in selected], marker="o", label=label)
    for axis, title in zip(axes, ("En yakın çift (böl ve yönet)", "Dışbükey sınır (böl ve yönet)")):
        axis.set(xscale="log", yscale="log", xlabel="Nokta sayısı", ylabel="Süre (s)", title=title)
        axis.grid(True, alpha=0.3)
        axis.legend(fontsize="small")
    finish(fig, "dagilim_karsilastirma.png")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for method, label, color in (("Z-sırası", "Z-sırası", "#2a78d6"), ("x sırası", "Yalnız x sırası", "#eb6834")):
        selected = [r for r in tradeoff if r["yontem"] == method]
        ks = [str(r["k"]) for r in selected]
        axes[0].plot(ks, [r["tam_isabet_yuzde"] for r in selected], marker="o", label=label, color=color)
        axes[1].plot(ks, [r["medyan_s"] * 1000 for r in selected], marker="o", label=label, color=color)
    axes[0].set(title="Kesin çözümü bulma oranı", xlabel="Komşu sayısı k", ylabel="%", ylim=(0, 105))
    axes[1].set(title="Çalışma süresi", xlabel="Komşu sayısı k", ylabel="ms", ylim=(0, None))
    for axis in axes:
        axis.grid(True, alpha=0.3)
        axis.legend()
    finish(fig, "yaklasik_odunlesim.png")

    fig, axis = plt.subplots(figsize=(8, 5))
    ns = [r["n"] for r in operations]
    axis.plot(ns, [r["brute_force_mesafe_hesabi"] for r in operations], marker="o", label="Brute Force: n(n-1)/2")
    axis.plot(ns, [r["bol_yonet_mesafe_hesabi"] for r in operations], marker="o", label="Böl ve yönet: ölçülen")
    axis.plot(ns, [r["n_log2_n"] for r in operations], "--", color="gray", label="n log₂ n (referans)")
    axis.set(xscale="log", yscale="log", xlabel="Nokta sayısı", ylabel="Mesafe hesabı", title="Teori ve ölçüm")
    axis.grid(True, alpha=0.3)
    axis.legend()
    finish(fig, "islem_sayisi.png")


def main():
    distribution = distribution_experiment()
    tradeoff = tradeoff_experiment()
    operations = operation_experiment()
    write_csv(distribution, RESULTS / "dagilim_deneyi.csv")
    write_csv(tradeoff, RESULTS / "yaklasik_odunlesim.csv")
    write_csv(operations, RESULTS / "islem_sayisi.csv")
    plots(distribution, tradeoff, operations)
    lines = ["# Ek Deney Sonuçları", ""]
    for title, rows in (("Dağılımlara göre süre ve kalite", distribution),
                        ("Yaklaşık yöntemde komşu sayısı", tradeoff),
                        ("Mesafe hesabı sayıları", operations)):
        names = list(rows[0])
        lines += [f"## {title}", "", "| " + " | ".join(names) + " |", "|" + "---|" * len(names)]
        lines += ["| " + " | ".join(f"{v:.6g}" if isinstance(v, float) else str(v) for v in row.values()) + " |"
                  for row in rows]
        lines.append("")
    (ROOT / "reports" / "deney_analizi.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
