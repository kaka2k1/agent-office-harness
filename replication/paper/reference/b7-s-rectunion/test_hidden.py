import pytest

from rectunion import covered_ratio, max_overlap_depth, overlap_area, union_area


def test_union_single_and_disjoint():
    assert union_area([]) == 0
    assert union_area([(0, 0, 3, 2)]) == 6
    assert union_area([(0, 0, 1, 1), (5, 5, 7, 8)]) == 7


def test_union_overlap_counted_once():
    assert union_area([(0, 0, 4, 4), (2, 2, 6, 6)]) == 28
    assert union_area([(0, 0, 4, 4), (0, 0, 4, 4)]) == 16
    assert union_area([(0, 0, 10, 10), (2, 2, 3, 3), (4, 4, 9, 9)]) == 100


def test_union_cross_shape():
    assert union_area([(0, 1, 5, 2), (2, 0, 3, 5)]) == 5 + 5 - 1


def test_touching_rectangles_add_up_without_overlap():
    assert union_area([(0, 0, 2, 2), (2, 0, 4, 2)]) == 8
    assert union_area([(0, 0, 2, 2), (2, 2, 4, 4)]) == 8  # corner contact
    assert overlap_area((0, 0, 2, 2), (2, 0, 4, 2)) == 0
    assert overlap_area((0, 0, 2, 2), (2, 2, 4, 4)) == 0
    assert max_overlap_depth([(0, 0, 2, 2), (2, 0, 4, 2), (4, 0, 6, 2)]) == 1


def test_corners_in_any_order():
    assert union_area([(4, 4, 0, 0)]) == 16
    assert union_area([(0, 4, 4, 0), (2, 2, 6, 6)]) == 28
    assert overlap_area((4, 4, 0, 0), (2, 6, 6, 2)) == 4
    assert max_overlap_depth([(3, 3, 0, 0), (2, 2, 5, 5)]) == 2


def test_degenerate_rectangles_ignored():
    assert union_area([(1, 1, 1, 5), (0, 0, 0, 0), (2, 3, 9, 3)]) == 0
    assert union_area([(0, 0, 2, 2), (1, 1, 1, 9)]) == 4
    assert max_overlap_depth([(1, 1, 1, 5), (2, 2, 2, 2)]) == 0
    assert overlap_area((0, 0, 0, 5), (0, 0, 3, 3)) == 0


def test_floats_and_negative_coordinates():
    assert union_area([(-1.5, -1.5, 0.5, 0.5), (0, 0, 2, 2)]) == pytest.approx(4 + 4 - 0.25)
    assert union_area([(-5, -5, -1, -1), (-3, -3, 1, 1)]) == 16 + 16 - 4


def test_overlap_area():
    assert overlap_area((0, 0, 4, 4), (1, 1, 3, 3)) == 4
    assert overlap_area((0, 0, 4, 4), (3, 3, 10, 10)) == 1
    assert overlap_area((0, 0, 4, 4), (5, 5, 6, 6)) == 0
    assert overlap_area((0, 0, 4, 4), (0, 0, 4, 4)) == 16


def test_max_overlap_depth():
    assert max_overlap_depth([]) == 0
    assert max_overlap_depth([(0, 0, 1, 1)]) == 1
    assert max_overlap_depth([(0, 0, 4, 4), (1, 1, 5, 5), (2, 2, 6, 6)]) == 3
    assert max_overlap_depth([(0, 0, 4, 4), (1, 1, 5, 5), (3, 3, 6, 6), (10, 10, 11, 11)]) == 3


def test_pairwise_overlap_without_triple_region():
    rs = [(0, 0, 2, 2), (1, 1, 3, 3), (2, 0, 4, 2)]
    # first two overlap (1x1), second and third overlap? (1,1)-(3,3) vs (2,0)-(4,2): x 2..3, y 1..2 -> yes; first and third only touch
    assert max_overlap_depth(rs) == 2
    assert union_area(rs) == 4 + 4 + 4 - 1 - 1


def test_covered_ratio():
    assert covered_ratio([(0, 0, 5, 10)], (0, 0, 10, 10)) == pytest.approx(0.5)
    assert covered_ratio([], (0, 0, 10, 10)) == 0.0
    assert covered_ratio([(0, 0, 10, 10), (3, 3, 4, 4)], (0, 0, 10, 10)) == pytest.approx(1.0)


def test_covered_ratio_clips_to_bounds():
    assert covered_ratio([(-5, -5, 5, 5)], (0, 0, 10, 10)) == pytest.approx(0.25)
    assert covered_ratio([(8, 0, 20, 20), (-3, -3, 2, 20)], (0, 0, 10, 10)) == pytest.approx(0.4)
    assert covered_ratio([(20, 20, 30, 30)], (0, 0, 10, 10)) == 0.0
    assert covered_ratio([(10, 0, 20, 10)], (0, 0, 10, 10)) == 0.0  # only touches the bounds
    assert covered_ratio([(0, 0, 1, 1)], (10, 10, 0, 0)) == pytest.approx(0.01)


def test_covered_ratio_bad_bounds():
    with pytest.raises(ValueError):
        covered_ratio([(0, 0, 1, 1)], (0, 0, 0, 5))
    with pytest.raises(ValueError):
        covered_ratio([], (2, 2, 2, 2))


def test_many_rectangles_performance_and_value():
    rs = [(i, i, i + 10, i + 10) for i in range(40)]
    # staircase of 10x10 squares shifted by 1: union = 10*10 + 39 * (10 + 10 - 1)
    assert union_area(rs) == 100 + 39 * 19
