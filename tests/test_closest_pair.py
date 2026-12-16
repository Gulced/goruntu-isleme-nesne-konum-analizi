"""En yakın çift uygulamalarının doğruluk testleri."""

from collections import Counter
from math import hypot
from random import Random

import pytest

from src.closest_pair_brute_force import closest_pair_brute_force
from src.closest_pair_divide_conquer import closest_pair_divide_conquer


ALGORITHMS = (closest_pair_brute_force, closest_pair_divide_conquer)


def assert_valid_result(points, result, expected_distance):
    pair, distance = result
    # Tekrarlanan koordinatlar için çiftteki iki noktanın da girdide bulunması gerekir.
    assert not (Counter(pair) - Counter(points))
    assert distance == pytest.approx(hypot(pair[0][0] - pair[1][0], pair[0][1] - pair[1][1]))
    assert distance == pytest.approx(expected_distance)


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        ([(0, 0), (3, 4)], 5),
        ([(0, 0), (5, 5), (1, 0)], 1),
        ([(1, 2), (4, 5), (1, 2)], 0),
        ([(-8, -4), (-2, -1), (-3, -1)], 1),
        ([(0, 0), (2, 2), (5, 5), (6, 6)], 2**0.5),
        ([(0, 0), (0, 1), (1, 0), (1, 1)], 1),
        ([(0, i) for i in range(20)], 1),
    ],
)
def test_known_cases(points, expected):
    for algorithm in ALGORITHMS:
        assert_valid_result(points, algorithm(points), expected)


@pytest.mark.parametrize("count", [2, 3, 4, 10, 100, 500])
def test_random_points_match_brute_force(count):
    rng = Random(317 + count)
    points = [(rng.uniform(-1000, 1000), rng.uniform(-1000, 1000)) for _ in range(count)]
    brute_result = closest_pair_brute_force(points)
    divide_result = closest_pair_divide_conquer(points)
    assert_valid_result(points, brute_result, brute_result[1])
    assert_valid_result(points, divide_result, brute_result[1])


@pytest.mark.parametrize("algorithm", ALGORITHMS)
@pytest.mark.parametrize("points", [[], [(1, 2)]])
def test_too_few_points_raise_clear_error(algorithm, points):
    with pytest.raises(ValueError, match="En az iki nokta"):
        algorithm(points)
