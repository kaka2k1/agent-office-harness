import math

import pytest

from hull import convex_hull, hull_perimeter, is_inside_hull, polygon_area


def test_square_ccw_from_lowest_leftmost():
    pts = [(2, 2), (0, 0), (2, 0), (0, 2)]
    assert convex_hull(pts) == [(0, 0), (2, 0), (2, 2), (0, 2)]


def test_interior_points_dropped():
    pts = [(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (1, 3), (3, 1)]
    assert convex_hull(pts) == [(0, 0), (4, 0), (4, 4), (0, 4)]


def test_collinear_boundary_points_excluded():
    pts = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)]
    assert convex_hull(pts) == [(0, 0), (2, 0), (2, 2), (0, 2)]


def test_duplicates_and_lists_accepted():
    pts = [[0, 0], (0, 0), [3, 0], (3, 0), [0, 3], (0, 3), (0, 3)]
    h = convex_hull(pts)
    assert h == [(0, 0), (3, 0), (0, 3)]
    assert all(isinstance(p, tuple) for p in h)


def test_start_is_smallest_x_then_smallest_y():
    pts = [(0, 5), (0, 1), (4, 3), (-1, 2)]
    h = convex_hull(pts)
    assert h[0] == (-1, 2)
    assert h == [(-1, 2), (0, 1), (4, 3), (0, 5)]


def test_degenerate_inputs():
    assert convex_hull([]) == []
    assert convex_hull([(5, 5), (5, 5)]) == [(5, 5)]
    assert convex_hull([(3, 1), (1, 1)]) == [(1, 1), (3, 1)]
    assert convex_hull([(0, 0), (1, 1), (2, 2), (3, 3), (1, 1)]) == [(0, 0), (3, 3)]
    assert convex_hull([(2, 0), (2, 5), (2, 3)]) == [(2, 0), (2, 5)]


def test_input_not_mutated():
    pts = [(3, 3), (0, 0), (3, 0), (0, 3)]
    copy = list(pts)
    convex_hull(pts)
    assert pts == copy


def test_polygon_area():
    assert polygon_area([(0, 0), (4, 0), (4, 3), (0, 3)]) == 12.0
    assert polygon_area([(0, 3), (4, 3), (4, 0), (0, 0)]) == 12.0  # clockwise -> still positive
    assert polygon_area([(0, 0), (4, 0), (0, 3)]) == 6.0
    assert polygon_area([(0, 0), (1, 1)]) == 0.0
    assert polygon_area([]) == 0.0
    assert isinstance(polygon_area([(0, 0), (2, 0), (0, 2)]), float)


def test_polygon_area_concave():
    # L-shape: 3x3 square minus a 1x1 corner
    assert polygon_area([(0, 0), (3, 0), (3, 1), (1, 1), (1, 3), (0, 3)]) == 5.0


def test_hull_perimeter():
    assert hull_perimeter([(0, 0), (3, 0), (3, 4), (0, 4), (1, 1)]) == pytest.approx(14.0)
    assert hull_perimeter([(0, 0), (3, 0), (0, 4)]) == pytest.approx(12.0)
    assert hull_perimeter([(1, 1)]) == 0.0
    assert hull_perimeter([]) == 0.0


def test_perimeter_degenerate_is_there_and_back():
    assert hull_perimeter([(0, 0), (3, 4)]) == pytest.approx(10.0)
    assert hull_perimeter([(0, 0), (3, 4), (6, 8), (3, 4)]) == pytest.approx(20.0)
    assert hull_perimeter([(0, 0), (5, 0), (2, 0)]) == pytest.approx(10.0)


def test_is_inside_hull():
    pts = [(0, 0), (4, 0), (4, 4), (0, 4)]
    assert is_inside_hull(pts, (2, 2)) is True
    assert is_inside_hull(pts, (4, 4)) is True      # vertex
    assert is_inside_hull(pts, (2, 0)) is True      # on an edge
    assert is_inside_hull(pts, (5, 2)) is False
    assert is_inside_hull(pts, (-1, -1)) is False
    assert is_inside_hull(pts + [(2, 2), (1, 1)], (3, 3)) is True


def test_is_inside_hull_degenerate():
    assert is_inside_hull([], (0, 0)) is False
    assert is_inside_hull([(1, 1)], (1, 1)) is True
    assert is_inside_hull([(1, 1)], (1, 2)) is False
    seg = [(0, 0), (4, 4)]
    assert is_inside_hull(seg, (2, 2)) is True
    assert is_inside_hull(seg, (5, 5)) is False
    assert is_inside_hull(seg, (2, 3)) is False
    assert math.isclose(polygon_area(convex_hull(seg)), 0.0)
