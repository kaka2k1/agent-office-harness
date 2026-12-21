import math

import pytest

from decay import (remaining, decay_constant, activity, mixture_activity, time_to_fraction,
                   half_life_from_two, correct_counts)


def test_remaining_whole_and_fractional_half_lives():
    assert remaining(100.0, 10.0, 0) == 100.0
    assert remaining(100.0, 10.0, 10.0) == pytest.approx(50.0)
    assert remaining(100.0, 10.0, 30.0) == pytest.approx(12.5)
    assert remaining(80.0, 4.0, 2.0) == pytest.approx(80 * 2 ** -0.5)
    assert remaining(0.0, 1.0, 5.0) == 0.0


def test_remaining_errors():
    for args in ((1, 0, 1), (1, -2, 1), (1, 1, -1), (-1, 1, 1)):
        with pytest.raises(ValueError):
            remaining(*args)


def test_decay_constant_and_activity():
    assert decay_constant(1.0) == pytest.approx(math.log(2))
    assert decay_constant(10.0) == pytest.approx(math.log(2) / 10)
    assert activity(1000.0, 10.0) == pytest.approx(1000 * math.log(2) / 10)
    with pytest.raises(ValueError):
        decay_constant(0)


def test_mixture_activity():
    srcs = [{"n0": 1000.0, "half_life": 10.0}, {"n0": 500.0, "half_life": 2.0}]
    a0 = mixture_activity(srcs, 0)
    assert a0 == pytest.approx(1000 * math.log(2) / 10 + 500 * math.log(2) / 2)
    a4 = mixture_activity(srcs, 4.0)
    expected = (1000 * 0.5 ** 0.4) * math.log(2) / 10 + (500 * 0.25) * math.log(2) / 2
    assert a4 == pytest.approx(expected)
    assert mixture_activity([], 3.0) == 0.0


def test_mixture_activity_single_source_halves_each_half_life():
    src = [{"n0": 2000.0, "half_life": 6.0}]
    assert mixture_activity(src, 6.0) == pytest.approx(mixture_activity(src, 0) / 2)
    assert mixture_activity(src, 18.0) == pytest.approx(mixture_activity(src, 0) / 8)


def test_time_to_fraction():
    assert time_to_fraction(0.5, 8.0) == pytest.approx(8.0)
    assert time_to_fraction(0.125, 8.0) == pytest.approx(24.0)
    assert time_to_fraction(1, 8.0) == 0.0
    assert time_to_fraction(0.1, 5730.0) == pytest.approx(5730 * math.log2(10))
    for bad in (0, -0.1, 1.5):
        with pytest.raises(ValueError):
            time_to_fraction(bad, 8.0)
    with pytest.raises(ValueError):
        time_to_fraction(0.5, 0)


def test_time_roundtrip_with_remaining():
    t = time_to_fraction(0.3, 12.5)
    assert remaining(1.0, 12.5, t) == pytest.approx(0.3)


def test_half_life_from_two():
    assert half_life_from_two(100.0, 0.0, 50.0, 7.0) == pytest.approx(7.0)
    assert half_life_from_two(800.0, 2.0, 100.0, 11.0) == pytest.approx(3.0)
    assert half_life_from_two(1000.0, 0, 300.0, 5.0) == pytest.approx(5 * math.log(2) / math.log(1000 / 300))


@pytest.mark.parametrize("args", [
    (100, 5, 50, 5), (100, 5, 50, 4), (50, 0, 100, 5), (100, 0, 100, 5), (100, 0, 0, 5), (100, 0, -1, 5),
])
def test_half_life_from_two_errors(args):
    with pytest.raises(ValueError):
        half_life_from_two(*args)


def test_correct_counts_sorted_input():
    out = correct_counts([(0.0, 100.0), (10.0, 50.0), (20.0, 25.0)], 10.0)
    assert out == [100.0, 100.0, 100.0]


def test_correct_counts_reference_is_earliest_time_not_first_item():
    out = correct_counts([(20.0, 25.0), (0.0, 100.0), (10.0, 50.0)], 10.0)
    assert out == [100.0, 100.0, 100.0]
    out = correct_counts([(5.0, 40.0), (3.0, 10.0)], 2.0)
    assert out == [round(40.0 * 2 ** 1.0, 6), 10.0]


def test_correct_counts_background_and_clipping():
    out = correct_counts([(0.0, 110.0), (6.0, 60.0), (12.0, 5.0), (18.0, 2.0)], 6.0, background=10.0)
    assert out == [100.0, 100.0, 0.0, 0.0]
    assert correct_counts([(1.0, 3.0)], 1.0, background=3.0) == [0.0]


def test_correct_counts_rounding_order_and_errors():
    out = correct_counts([(0, 1.0), (1, 1.0)], 3.0)
    assert out == [1.0, round(2 ** (1 / 3), 6)]
    assert correct_counts([], 5.0) == []
    with pytest.raises(ValueError):
        correct_counts([(0, 1)], 0)
    with pytest.raises(ValueError):
        correct_counts([(0, 1)], 5, background=-1)
