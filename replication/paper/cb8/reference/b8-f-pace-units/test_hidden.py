import pytest

import pace as m


def test_default_unit_is_km():
    assert m.pace(10, 3000) == 300.0
    assert m.finish_time(2.5, 301) == 753
    assert m.fmt_pace(299.5) == "5:00/km"
    assert m.split_times(2.5, 301) == [(1, 301), (2, 602), (2.5, 753)]
    assert m.race_table({"5K": 5}, 300) == [("5K", "25:00")]
    assert m.finish_time(2.5, 301, "km") == 753


def test_fmt_pace_with_unit_label_and_rounding():
    assert m.fmt_pace(300, "mi") == "5:00/mi"
    assert m.fmt_pace(299.5, "mi") == "5:00/mi"
    assert m.fmt_pace(59.5, "km") == "1:00/km"
    assert m.fmt_pace(60.5, unit="mi") == "1:01/mi"
    assert m.fmt_pace(62.5, "mi") == "1:03/mi"
    assert m.fmt_pace(482.8032, "mi") == "8:03/mi"
    assert m.fmt_pace(3600, "km") == "60:00/km"


def test_pace_per_mile():
    assert m.pace(10, 3000, "mi") == pytest.approx(482.8032)
    assert m.pace(8.04672, 2400, "mi") == pytest.approx(480.0)
    assert m.pace(10, 3000, unit="km") == 300.0
    assert m.fmt_pace(m.pace(10, 3000, "mi"), "mi") == "8:03/mi"


def test_finish_time_in_miles():
    assert m.finish_time(1.609344, 480, "mi") == 480
    assert m.finish_time(16.09344, 500, "mi") == 5000
    assert m.finish_time(10, 480, "mi") == 2983
    assert m.finish_time(42.195, 450, unit="mi") == 11798
    assert m.finish_time(0, 480, "mi") == 0


def test_finish_time_exact_half_goes_up():
    assert m.finish_time(2.5, 301) == 753       # 752.5
    assert m.finish_time(2.5, 301, "km") == 753


def test_split_times_in_miles():
    assert m.split_times(10, 480, "mi") == [(1, 480), (2, 960), (3, 1440), (4, 1920), (5, 2400),
                                             (6, 2880), (6.21, 2983)]
    assert m.split_times(5, 400, unit="mi") == [(1, 400), (2, 800), (3, 1200), (3.11, 1243)]


def test_exact_number_of_miles_has_no_partial_split():
    # 8.04672 km is exactly 5 miles (floating point may be off by 1e-15)
    assert m.split_times(8.04672, 480, "mi") == [(1, 480), (2, 960), (3, 1440), (4, 1920), (5, 2400)]
    assert m.split_times(5, 300) == [(1, 300), (2, 600), (3, 900), (4, 1200), (5, 1500)]
    assert m.split_times(1.609344, 480, "mi") == [(1, 480)]


def test_tiny_remainder_is_dropped_and_small_one_kept():
    assert m.split_times(5.004, 300) == [(1, 300), (2, 600), (3, 900), (4, 1200), (5, 1500)]
    assert m.split_times(5.006, 300)[-2:] == [(5, 1500), (5.01, 1502)]
    # shorter than one full unit: only the partial split
    assert m.split_times(0.8, 300) == [(0.8, 240)]
    assert m.split_times(0.8, 300, "mi") == [(0.5, 149)]


def test_race_table_units_and_order():
    d = {"10K": 10, "Tiny": 2.5, "5K": 5, "Also5": 5}
    assert m.race_table(d, 301) == [("Tiny", "12:33"), ("5K", "25:05"), ("Also5", "25:05"), ("10K", "50:10")]
    assert m.race_table({"5K": 5, "10K": 10}, 480, "mi") == [("5K", "24:51"), ("10K", "49:43")]
    assert m.race_table({"Half": 21.0975}, 300) == [("Half", "1:45:29")]
    assert m.race_table({}, 300, "mi") == []


def test_unknown_unit_is_error_everywhere():
    for call in (
        lambda: m.fmt_pace(300, "yd"),
        lambda: m.pace(10, 3000, "m"),
        lambda: m.finish_time(10, 300, "MI"),
        lambda: m.split_times(10, 300, "miles"),
        lambda: m.race_table({}, 300, "x"),
    ):
        with pytest.raises(ValueError):
            call()


def test_invalid_numbers_still_rejected_with_unit():
    with pytest.raises(ValueError):
        m.pace(0, 100, "mi")
    with pytest.raises(ValueError):
        m.finish_time(-1, 300, "mi")
    with pytest.raises(ValueError):
        m.split_times(5, 0, "mi")
    with pytest.raises(ValueError):
        m.split_times(0, 300, "mi")
