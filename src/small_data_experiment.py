"""Az sayıda noktada yöntemlerin süresi.

Çalıştırma: python -m src.small_data_experiment
"""

import csv
import random
import statistics
import timeit

from .closest_pair_brute_force import closest_pair_brute_force
from .closest_pair_divide_conquer import closest_pair_divide_conquer
from .convex_hull import convex_hull
from .convex_hull_divide_conquer import convex_hull_divide_conquer
from .experiments import RESULTS, uniform

SIZES = (8, 20, 50, 100)
METHODS = {"brute_ms": closest_pair_brute_force, "bol_yonet_ms": closest_pair_divide_conquer,
           "graham_ms": convex_hull, "sinir_bol_yonet_ms": convex_hull_divide_conquer}
CALLS, REPEATS = 500, 7


def main():
    rows = []
    for n in SIZES:
        points = uniform(n, random.Random(317 + n))
        row = {"n": n}
        for name, function in METHODS.items():
            samples = timeit.repeat(lambda: function(points), number=CALLS, repeat=REPEATS)
            row[name] = round(statistics.median(samples) / CALLS * 1000, 4)
        rows.append(row)
        print(row)
    with open(RESULTS / "az_veri.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
