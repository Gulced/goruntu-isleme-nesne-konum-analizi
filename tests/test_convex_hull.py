from random import Random

import pytest

from src.convex_hull import convex_hull


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def assert_hull_properties(points, hull):
    assert len(hull) == len(set(hull))
    assert set(hull) <= set(points)
    if not points:
        assert hull == []
    elif len(hull) == 1:
        assert all(point == hull[0] for point in points)
    elif len(hull) == 2:
        a, b = hull
        for point in points:
            assert cross(a, b, point) == 0
            assert min(a[0], b[0]) <= point[0] <= max(a[0], b[0])
            assert min(a[1], b[1]) <= point[1] <= max(a[1], b[1])
    else:
        for i, a in enumerate(hull):
            b = hull[(i + 1) % len(hull)]
            assert cross(a, b, hull[(i + 2) % len(hull)]) > 0
            assert all(cross(a, b, point) >= 0 for point in points)


@pytest.mark.parametrize(("points", "expected"), [
    ([], []),
    ([(2, 3)], [(2, 3)]),
    ([(2, 3), (1, 1)], [(1, 1), (2, 3)]),
    ([(0, 0), (2, 0), (1, 2)], [(0, 0), (2, 0), (1, 2)]),
    ([(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 0), (1, 0), (1, 1), (0, 1)]),
    ([(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (1, 1), (2, 0)], [(0, 0), (4, 0), (4, 4), (0, 4)]),
    ([(0, 0), (2, 0), (0, 2), (0, 0), (2, 0)], [(0, 0), (2, 0), (0, 2)]),
    ([(2, 2), (0, 0), (1, 1), (-1, -1), (2, 2)], [(-1, -1), (2, 2)]),
    ([(-3, -2), (-1, -2), (-1, 0), (-3, 0), (-2, -1)], [(-3, -2), (-1, -2), (-1, 0), (-3, 0)]),
    ([(4, 4), (4, 4)], [(4, 4)]),
])
def test_known_hulls(points, expected):
    hull = convex_hull(points)
    assert hull == expected
    assert_hull_properties(points, hull)


def test_random_hull_properties():
    rng = Random(317)
    for _ in range(20):
        points = [(rng.randint(-50, 50), rng.randint(-50, 50)) for _ in range(100)]
        assert_hull_properties(points, convex_hull(points))
