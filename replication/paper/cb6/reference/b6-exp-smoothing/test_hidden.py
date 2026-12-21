import pytest

from forecast import best_alpha, mape, seasonal_index, smooth


def test_smooth_basic():
    fitted, nxt = smooth([10, 12, 11, 15], 0.5)
    assert fitted == pytest.approx([10, 10, 11, 11])
    assert nxt == pytest.approx(13.0)


def test_smooth_alpha_one_follows_last_value():
    fitted, nxt = smooth([3, 5, 9], 1)
    assert fitted == pytest.approx([3, 3, 5])
    assert nxt == pytest.approx(9)


def test_smooth_single_point_and_float_type():
    fitted, nxt = smooth([7], 0.3)
    assert fitted == [7.0] and isinstance(fitted[0], float)
    assert nxt == pytest.approx(7.0)
    f2, n2 = smooth([0, 100], 0.25)
    assert f2 == pytest.approx([0, 0]) and n2 == pytest.approx(25.0)


def test_smooth_validation_and_input_untouched():
    series = [1, 2, 3]
    for bad in (0, -0.1, 1.1):
        with pytest.raises(ValueError):
            smooth(series, bad)
    with pytest.raises(ValueError):
        smooth([], 0.5)
    smooth(series, 0.5)
    assert series == [1, 2, 3]


def test_mape_skips_first_point():
    assert mape([10, 12, 11, 15], [10, 10, 11, 11]) == pytest.approx(14.4444, abs=1e-4)
    assert mape([100, 50], [10, 40]) == 20.0


def test_mape_skips_zero_actuals_and_handles_negatives():
    assert mape([5, 0, 10, 20], [5, 3, 8, 25]) == 22.5
    assert mape([-10, -20], [-10, -15]) == 25.0


def test_mape_none_when_nothing_to_score():
    assert mape([5], [5]) is None
    assert mape([5, 0, 0], [5, 1, 2]) is None
    assert mape([], []) is None
    with pytest.raises(ValueError):
        mape([1, 2], [1])


def test_best_alpha():
    assert best_alpha([5, 5, 5, 5]) == 0.1                       # all equal -> smallest alpha
    assert best_alpha([5, 5, 5, 5], candidates=(0.9, 0.5)) == 0.5
    assert best_alpha([1, 2, 3, 4, 5, 6]) == 0.9
    assert best_alpha([1, 2, 3, 4, 5, 6], candidates=(0.7, 0.3)) == 0.7
    with pytest.raises(ValueError):
        best_alpha([1])


def test_seasonal_index_full_cycles():
    assert seasonal_index([10, 20, 30, 10, 20, 30], 3) == [0.5, 1.0, 1.5]
    assert seasonal_index([100, 80, 120, 100, 110, 90, 130, 110], 4) == [1.0, 0.8095, 1.1905, 1.0]
    assert seasonal_index([4, 8, 6], 1) == [1.0]


def test_seasonal_index_ignores_trailing_partial_cycle():
    assert seasonal_index([10, 20, 30, 10, 20, 30, 99, 99], 3) == [0.5, 1.0, 1.5]


def test_seasonal_index_errors():
    with pytest.raises(ValueError):
        seasonal_index([1, 2, 3], 0)
    with pytest.raises(ValueError):
        seasonal_index([1, 2], 3)
    with pytest.raises(ValueError):
        seasonal_index([0, 0, 0], 3)
