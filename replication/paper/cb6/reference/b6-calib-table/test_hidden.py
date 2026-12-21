import pytest

from calib import CalibTable, convert_series

PTS = [(0, 0.0), (100, 10.0), (200, 40.0)]       # slopes 0.1 then 0.3


def test_sorted_attributes_from_unsorted_input():
    t = CalibTable([(200, 40.0), (0, 0.0), (100, 10.0)])
    assert t.xs == [0, 100, 200]
    assert t.ys == [0.0, 10.0, 40.0]


def test_convert_interpolates_unsorted_input():
    t = CalibTable([(200, 40.0), (0, 0.0), (100, 10.0)])
    assert t.convert(50) == 5.0
    assert t.convert(150) == 25.0
    assert t.convert(100) == 10.0
    assert t.convert(25) == 2.5


def test_convert_exact_knots():
    t = CalibTable(PTS)
    assert t.convert(0) == 0.0
    assert t.convert(100) == 10.0
    assert t.convert(200) == 40.0


def test_convert_clamps_by_default():
    t = CalibTable(PTS)
    assert t.convert(-50) == 0.0
    assert t.convert(300) == 40.0
    assert t.convert(-50, extrapolate=False) == 0.0


def test_extrapolate_uses_nearest_segment_slope():
    t = CalibTable(PTS)
    assert t.convert(300, extrapolate=True) == 70.0      # last slope 0.3
    assert t.convert(-100, extrapolate=True) == -10.0    # first slope 0.1
    assert t.convert(250, extrapolate=True) == 55.0
    assert t.convert(150, extrapolate=True) == 25.0      # inside: normal interpolation
    assert t.convert(200, extrapolate=True) == 40.0


def test_rounding_four_decimals():
    t = CalibTable([(0, 0.0), (3, 1.0)])
    assert t.convert(1) == 0.3333
    assert t.convert(2) == 0.6667


def test_duplicate_points():
    t = CalibTable([(0, 1.0), (0, 1.0), (10, 2.0)])
    assert t.xs == [0, 10] and t.ys == [1.0, 2.0]
    with pytest.raises(ValueError):
        CalibTable([(0, 1.0), (0, 2.0), (10, 3.0)])


def test_too_few_points():
    with pytest.raises(ValueError):
        CalibTable([])
    with pytest.raises(ValueError):
        CalibTable([(1, 1.0)])
    with pytest.raises(ValueError):
        CalibTable([(1, 1.0), (1, 1.0)])


def test_inverse_increasing():
    t = CalibTable(PTS)
    assert t.inverse(5.0) == 50.0
    assert t.inverse(25.0) == 150.0
    assert t.inverse(10.0) == 100.0
    assert t.inverse(-5) == 0.0
    assert t.inverse(99) == 200.0
    assert t.inverse(70.0, extrapolate=True) == 300.0
    assert t.inverse(-10.0, extrapolate=True) == -100.0


def test_inverse_decreasing_table():
    t = CalibTable([(0, 100.0), (10, 50.0), (20, 10.0)])      # NTC-like
    assert t.inverse(75.0) == 5.0
    assert t.inverse(30.0) == 15.0
    assert t.inverse(50.0) == 10.0
    assert t.inverse(100.0) == 0.0
    assert t.inverse(200.0) == 0.0       # above every value -> smallest raw
    assert t.inverse(-5.0) == 20.0       # below every value -> largest raw
    assert t.inverse(-30.0, extrapolate=True) == 30.0
    assert t.inverse(150.0, extrapolate=True) == -10.0


def test_inverse_requires_strict_monotonic():
    with pytest.raises(ValueError):
        CalibTable([(0, 0.0), (10, 5.0), (20, 5.0)]).inverse(3.0)
    with pytest.raises(ValueError):
        CalibTable([(0, 0.0), (10, 5.0), (20, 1.0)]).inverse(3.0)
    # convert still works on such a table
    assert CalibTable([(0, 0.0), (10, 5.0), (20, 1.0)]).convert(15) == 3.0


def test_convert_series_keeps_none_and_order():
    t = CalibTable(PTS)
    assert convert_series(t, [150, None, 0, 300]) == [25.0, None, 0.0, 40.0]
    assert convert_series(t, [300, None], extrapolate=True) == [70.0, None]
    assert convert_series(t, []) == []
