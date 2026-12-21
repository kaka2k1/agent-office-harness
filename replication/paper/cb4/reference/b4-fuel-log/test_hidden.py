import pytest

from fuel import (average_consumption, cost_per_km, range_estimate, segments,
                  worst_segment)

LOG = [
    {"odo": 500, "liters": 10, "full": False, "cost": 1000},
    {"odo": 1000, "liters": 40, "full": True, "cost": 4000},
    {"odo": 1300, "liters": 20, "full": False, "cost": 2200},
    {"odo": 1600, "liters": 18.5, "full": True, "cost": 2000},
    {"odo": 2000, "liters": 28, "full": True, "cost": 3100},
    {"odo": 2100, "liters": 5, "full": False, "cost": 600},
]


def test_segments_values():
    segs = segments(LOG)
    assert len(segs) == 2
    assert segs[0] == {"from_odo": 1000, "to_odo": 1600, "km": 600, "liters": 38.5,
                       "cost": 4200, "l_per_100km": 6.42}
    assert segs[1] == {"from_odo": 1600, "to_odo": 2000, "km": 400, "liters": 28,
                       "cost": 3100, "l_per_100km": 7.0}


def test_starting_full_fill_not_counted():
    log = [{"odo": 0, "liters": 50, "full": True, "cost": 5000},
           {"odo": 100, "liters": 8, "full": True, "cost": 800}]
    segs = segments(log)
    assert segs[0]["liters"] == 8
    assert segs[0]["l_per_100km"] == 8.0
    assert segs[0]["cost"] == 800


def test_entries_before_first_full_ignored():
    log = [{"odo": 10, "liters": 30, "full": False, "cost": 3000},
           {"odo": 50, "liters": 12, "full": False, "cost": 1200},
           {"odo": 100, "liters": 20, "full": True, "cost": 2000},
           {"odo": 300, "liters": 14, "full": True, "cost": 1400}]
    segs = segments(log)
    assert len(segs) == 1
    assert segs[0]["from_odo"] == 100 and segs[0]["liters"] == 14


def test_unsorted_input_is_sorted_by_odometer():
    shuffled = [LOG[3], LOG[0], LOG[5], LOG[1], LOG[4], LOG[2]]
    assert segments(shuffled) == segments(LOG)


def test_input_not_mutated():
    log = [dict(e) for e in reversed(LOG)]
    snapshot = [dict(e) for e in log]
    segments(log)
    assert log == snapshot


def test_no_segments():
    assert segments([]) == []
    one = [{"odo": 0, "liters": 40, "full": True, "cost": 100}]
    assert segments(one) == []
    assert average_consumption(one) is None
    assert cost_per_km([]) is None
    assert worst_segment([]) is None
    assert range_estimate([], 50) is None


def test_average_is_weighted_by_distance():
    # mean of segment values would be (6.42 + 7.0) / 2 = 6.71
    assert average_consumption(LOG) == 6.65


def test_cost_per_km():
    # (4200 + 3100) / 1000 km
    assert cost_per_km(LOG) == 7.3


def test_worst_segment_and_tie_goes_to_earliest():
    assert worst_segment(LOG)["from_odo"] == 1600
    tie = [{"odo": 0, "liters": 40, "full": True, "cost": 0},
           {"odo": 100, "liters": 10, "full": True, "cost": 0},
           {"odo": 300, "liters": 20, "full": True, "cost": 0}]
    assert worst_segment(tie)["from_odo"] == 0


def test_odometer_not_advancing_raises():
    log = [{"odo": 100, "liters": 40, "full": True, "cost": 0},
           {"odo": 100, "liters": 5, "full": True, "cost": 0}]
    with pytest.raises(ValueError):
        segments(log)


def test_invalid_entries_raise():
    with pytest.raises(ValueError):
        segments([{"odo": 0, "liters": 0, "full": True, "cost": 0}])
    with pytest.raises(ValueError):
        segments([{"odo": -5, "liters": 5, "full": True, "cost": 0}])


def test_range_estimate():
    assert range_estimate(LOG, 50) == 751      # floor(50 / 6.65 * 100)
    with pytest.raises(ValueError):
        range_estimate(LOG, 0)
