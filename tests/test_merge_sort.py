from random import Random

import pytest

from src.merge_sort import merge_sort


@pytest.mark.parametrize("points", [
    [(0, 0), (1, 0), (1, 2), (3, 1)],
    [(3, 1), (1, 2), (1, 0), (0, 0)],
    [(1, 1), (0, 0), (1, 1), (0, 0)],
    [(-1, 4), (-5, -2), (0, -8), (-1, -3)],
    [],
])
def test_points(points):
    original = points.copy()
    assert merge_sort(points) == sorted(points)
    assert points == original


def test_random_points():
    rng = Random(317)
    points = [(rng.randint(-100, 100), rng.randint(-100, 100)) for _ in range(500)]
    assert merge_sort(points) == sorted(points)


def test_custom_key_is_stable():
    points = [(3, 1), (1, 2), (2, 1), (0, 2)]
    assert merge_sort(points, key=lambda point: point[1]) == [(3, 1), (2, 1), (1, 2), (0, 2)]
