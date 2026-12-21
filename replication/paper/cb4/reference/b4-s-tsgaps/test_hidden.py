import pytest

from tsgaps import coverage, detect_gaps, fill_gaps


def test_detect_gaps_basic():
    assert detect_gaps([0, 10, 20, 50, 60], 10) == [(20, 50, 2)]
    assert detect_gaps([0, 10, 20], 10) == []
    assert detect_gaps([], 10) == []
    assert detect_gaps([5], 10) == []


def test_detect_gaps_unsorted_and_duplicates():
    assert detect_gaps([60, 0, 10, 10, 50, 20], 10) == [(20, 50, 2)]


def test_detect_gaps_off_grid_spacing_counts_grid_steps_strictly_before_next():
    # diff 25 with interval 10 -> missing steps at +10 and +20
    assert detect_gaps([0, 25], 10) == [(0, 25, 2)]
    # diff 11 -> one missing step (+10)
    assert detect_gaps([0, 11], 10) == [(0, 11, 1)]
    # jitter below one interval is not a gap
    assert detect_gaps([0, 10, 19, 29], 10) == []
    assert detect_gaps([0, 10, 21], 10) == [(10, 21, 1)]


def test_detect_gaps_multiple_gaps():
    assert detect_gaps([0, 30, 31, 100], 10) == [(0, 30, 2), (31, 100, 6)]


def test_fill_ffill():
    pts = [(0, 1.0), (10, 2.0), (40, 5.0)]
    assert fill_gaps(pts, 10) == [(0, 1.0), (10, 2.0), (20, 2.0), (30, 2.0), (40, 5.0)]


def test_fill_null_mode():
    assert fill_gaps([(0, 1), (30, 4)], 10, mode="null") == [(0, 1), (10, None), (20, None), (30, 4)]


def test_fill_linear_mode():
    got = fill_gaps([(0, 10.0), (40, 50.0)], 10, mode="linear")
    assert [t for t, _ in got] == [0, 10, 20, 30, 40]
    assert [v for _, v in got] == pytest.approx([10.0, 20.0, 30.0, 40.0, 50.0])
    got = fill_gaps([(0, 0), (25, 10)], 10, mode="linear")
    assert [t for t, _ in got] == [0, 10, 20, 25]
    assert [v for _, v in got] == pytest.approx([0, 4.0, 8.0, 10])


def test_fill_linear_with_none_endpoint_yields_none():
    got = fill_gaps([(0, None), (30, 3.0), (60, 6.0)], 10, mode="linear")
    assert got == [(0, None), (10, None), (20, None), (30, 3.0), (40, pytest.approx(4.0)), (50, pytest.approx(5.0)), (60, 6.0)]


def test_fill_max_missing_leaves_long_gaps_alone():
    pts = [(0, 1), (30, 2), (100, 3)]
    got = fill_gaps(pts, 10, mode="ffill", max_missing=2)
    # gap 0..30 has 2 missing -> filled; gap 30..100 has 6 missing -> untouched
    assert got == [(0, 1), (10, 1), (20, 1), (30, 2), (100, 3)]
    # max_missing=0 fills nothing
    assert fill_gaps(pts, 10, max_missing=0) == pts


def test_fill_sorts_and_last_duplicate_wins():
    pts = [(20, "c"), (0, "a"), (20, "z"), (0, "b")]
    assert fill_gaps(pts, 10) == [(0, "b"), (10, "b"), (20, "z")]


def test_fill_does_not_modify_input_and_handles_small_inputs():
    pts = [(10, 1), (0, 0)]
    fill_gaps(pts, 5)
    assert pts == [(10, 1), (0, 0)]
    assert fill_gaps([], 5) == []
    assert fill_gaps([(3, 7)], 5) == [(3, 7)]


def test_fill_off_grid_next_point_is_kept_as_is():
    assert fill_gaps([(0, 1), (25, 2)], 10) == [(0, 1), (10, 1), (20, 1), (25, 2)]


def test_validation():
    with pytest.raises(ValueError):
        fill_gaps([(0, 1)], 0)
    with pytest.raises(ValueError):
        fill_gaps([(0, 1)], 10, mode="spline")
    with pytest.raises(ValueError):
        detect_gaps([0, 1], -5)
    with pytest.raises(ValueError):
        coverage([], 0, 0, 10)


def test_coverage():
    pts = [(0, 1), (10, 1), (30, 1), (35, 1)]
    # grid 0,10,20,30,40 -> present 0,10,30 -> 3/5 (35 is off-grid and does not count)
    assert coverage(pts, 10, 0, 40) == pytest.approx(0.6)
    assert coverage(pts, 10, 0, 39) == pytest.approx(0.75)
    assert coverage([], 10, 0, 20) == 0.0
    # empty range of slots -> 1.0
    assert coverage([], 10, 50, 40) == 1.0
