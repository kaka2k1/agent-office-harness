import pytest

import pace as m


def test_parse_time():
    assert m.parse_time("25:10") == 1510
    assert m.parse_time("1:05:30") == 3930
    for bad in ("", "5", "1:2:3:4", "a:10", "10:75", "1:60:00"):
        with pytest.raises(ValueError):
            m.parse_time(bad)


def test_fmt_duration():
    assert m.fmt_duration(59.4) == "0:59"
    assert m.fmt_duration(3599.6) == "1:00:00"
    assert m.fmt_duration(3725) == "1:02:05"


def test_fmt_pace_rounds_half_up():
    assert m.fmt_pace(300) == "5:00/km"
    assert m.fmt_pace(299.5) == "5:00/km"
    assert m.fmt_pace(299.4) == "4:59/km"
    assert m.fmt_pace(60.5) == "1:01/km"


def test_pace_and_finish_time():
    assert m.pace(10, 3000) == 300.0
    assert m.finish_time(10, 300) == 3000
    assert m.finish_time(2.5, 301) == 753
    with pytest.raises(ValueError):
        m.pace(0, 100)
    with pytest.raises(ValueError):
        m.finish_time(5, 0)


def test_split_times():
    assert m.split_times(3, 300) == [(1, 300), (2, 600), (3, 900)]
    assert m.split_times(2.5, 301) == [(1, 301), (2, 602), (2.5, 753)]
    assert m.split_times(5.004, 300)[-1] == (5, 1500)


def test_race_table():
    assert m.race_table({"10K": 10, "5K": 5}, 300) == [("5K", "25:00"), ("10K", "50:00")]
