from math import cos, dist, sin, tau
from random import Random

import numpy as np
import cv2
import pytest

from src.closest_pair_approximate import closest_pair_approximate
from src.closest_pair_brute_force import closest_pair_brute_force
from src.closest_pair_divide_conquer import closest_pair_divide_conquer
from src.convex_hull import convex_hull
from src.convex_hull_divide_conquer import convex_hull_divide_conquer
from src.image_processing import detect_object_centers


@pytest.mark.parametrize("points", [
    [], [(2, 3)], [(2, 3), (1, 1)], [(4, 4), (4, 4)],
    [(0, 0), (1, 0), (1, 1), (0, 1)],
    [(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (1, 1), (2, 0)],
    [(2, 2), (0, 0), (1, 1), (-1, -1), (2, 2)],
    [(0, y) for y in range(10)], [(x, 0) for x in range(10)],
])
def test_dc_hull_matches_graham_on_special_cases(points):
    assert convex_hull_divide_conquer(points) == convex_hull(points)


def test_dc_hull_matches_graham_on_random_inputs():
    rng = Random(317)
    for trial in range(600):
        span = rng.choice((2, 5, 50, 10_000))
        points = [(rng.randint(-span, span), rng.randint(-span, span)) for _ in range(rng.randint(1, 80))]
        assert convex_hull_divide_conquer(points) == convex_hull(points), (trial, points)


def test_dc_hull_matches_graham_when_all_points_are_on_hull():
    points = [(round(1e6 * cos(tau * i / 500)), round(1e6 * sin(tau * i / 500))) for i in range(500)]
    assert convex_hull_divide_conquer(points) == convex_hull(points)


def test_approximate_returns_real_pair_never_better_than_optimum():
    rng = Random(317)
    for _ in range(100):
        points = [(rng.randint(-100, 100), rng.randint(-100, 100)) for _ in range(60)]
        pair, distance = closest_pair_approximate(points)
        assert distance == pytest.approx(dist(*pair))
        assert distance >= closest_pair_brute_force(points)[1]


def test_approximate_with_all_neighbours_is_exact():
    rng = Random(1)
    points = [(rng.randint(-1000, 1000), rng.randint(-1000, 1000)) for _ in range(50)]
    assert closest_pair_approximate(points, k=49)[1] == closest_pair_brute_force(points)[1]


def test_approximate_handles_duplicates_and_bad_input():
    assert closest_pair_approximate([(1, 1), (1, 1)])[1] == 0
    with pytest.raises(ValueError):
        closest_pair_approximate([(1, 1)])
    with pytest.raises(ValueError):
        closest_pair_approximate([(1, 1), (2, 2)], k=0)


def test_trace_does_not_change_results():
    rng = Random(5)
    points = [(rng.randint(0, 500), rng.randint(0, 500)) for _ in range(100)]
    trace: list = []
    assert closest_pair_divide_conquer(points, trace) == closest_pair_divide_conquer(points)
    assert {"bol", "serit", "taban", "karsilastir"} <= {e["tip"] for e in trace}
    for function in (convex_hull, convex_hull_divide_conquer):
        steps: list = []
        assert function(points, steps) == function(points)
        assert steps


def test_exclude_border_skips_partial_objects():
    image = np.full((100, 100, 3), 255, dtype=np.uint8)
    cv2.circle(image, (0, 50), 20, (0, 0, 0), -1)
    cv2.circle(image, (60, 50), 15, (0, 0, 0), -1)
    assert len(detect_object_centers(image)) == 2
    assert detect_object_centers(image, exclude_border=True) == [(60, 50)]
