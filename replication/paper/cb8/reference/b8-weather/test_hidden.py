import math

import pytest

from weather import daily_summary, mean_wind_direction, wind_chill, degree_days


def R(ts, t=None, rain=None, **kw):
    d = {"ts": ts, "temp_c": t, "rain_mm": rain}
    d.update(kw)
    return d


def test_daily_basic():
    rows = [R("2024-03-01T00:00", 4.0, 0.0), R("2024-03-01T12:00", 10.0, 1.5),
            R("2024-03-01T18:00", 7.0, 0.25), R("2024-03-02T06:00", -2.0, None)]
    out = daily_summary(rows)
    assert list(out) == ["2024-03-01", "2024-03-02"]
    d1 = out["2024-03-01"]
    assert set(d1) == {"tmin", "tmax", "tmean", "rain_total", "n"}
    assert (d1["tmin"], d1["tmax"], d1["tmean"], d1["rain_total"], d1["n"]) == (4.0, 10.0, 7.0, 1.75, 3)
    d2 = out["2024-03-02"]
    assert (d2["tmin"], d2["tmax"], d2["tmean"], d2["rain_total"], d2["n"]) == (-2.0, -2.0, -2.0, 0.0, 1)


def test_daily_duplicate_timestamp_last_wins():
    rows = [R("2024-03-01T10:00", 5.0, 2.0), R("2024-03-01T11:00", 9.0, 1.0),
            R("2024-03-01T10:00", 15.0, None)]
    d = daily_summary(rows)["2024-03-01"]
    assert d["n"] == 2
    assert d["tmean"] == 12.0
    assert d["tmin"] == 9.0 and d["tmax"] == 15.0
    assert d["rain_total"] == 1.0  # the replaced reading's 2.0 mm is gone


def test_daily_invalid_temperature_and_bounds():
    rows = [R("2024-07-01T00:00", 60.0), R("2024-07-01T01:00", 60.1), R("2024-07-01T02:00", -90.0),
            R("2024-07-01T03:00", -90.5), R("2024-07-01T04:00", None), {"ts": "2024-07-01T05:00"}]
    d = daily_summary(rows)["2024-07-01"]
    assert d["tmax"] == 60.0 and d["tmin"] == -90.0
    assert d["tmean"] == -15.0
    assert d["n"] == 6


def test_daily_no_valid_temperature():
    d = daily_summary([R("2024-01-05T00:00", 99.0, 0.0), R("2024-01-05T01:00", None)])["2024-01-05"]
    assert d["tmin"] is None and d["tmax"] is None and d["tmean"] is None
    assert d["n"] == 2 and d["rain_total"] == 0.0
    assert daily_summary([]) == {}


def test_daily_rain_ignores_negative_and_rounds():
    rows = [R("2024-05-01T00:00", 10.0, 0.1), R("2024-05-01T01:00", 10.0, 0.2),
            R("2024-05-01T02:00", 10.0, -0.4), R("2024-05-01T03:00", 10.0, -1.0),
            R("2024-05-01T04:00", 10.0, 0.0)]
    d = daily_summary(rows)["2024-05-01"]
    assert d["rain_total"] == 0.3
    only_bad = daily_summary([R("2024-05-02T00:00", 1.0, -3.0)])["2024-05-02"]
    assert only_bad["rain_total"] == 0.0


def test_daily_mean_rounding():
    rows = [R("2024-06-01T00:00", 1.0), R("2024-06-01T01:00", 2.0), R("2024-06-01T02:00", 2.0)]
    assert daily_summary(rows)["2024-06-01"]["tmean"] == 1.67


def test_mean_wind_direction_wraparound():
    assert mean_wind_direction([5, 5], [350, 10]) == 0.0
    assert mean_wind_direction([2], [270]) == 270.0
    assert mean_wind_direction([1, 1], [90, 180]) == 135.0
    assert mean_wind_direction([1, 1], [270, 180]) == 225.0
    assert mean_wind_direction([3, 3], [355, 5]) == 0.0


def test_mean_wind_direction_weighting_and_rounding():
    got = mean_wind_direction([10, 1], [0, 90])
    assert got == pytest.approx(math.degrees(math.atan2(1, 10)), abs=0.05)
    assert mean_wind_direction([1, 1], [359.9, 359.9]) == 359.9
    assert mean_wind_direction([1], [359.96]) == 0.0
    assert mean_wind_direction([4, 4], [300, 330]) == 315.0


def test_mean_wind_direction_missing_and_cancelling():
    assert mean_wind_direction([], []) is None
    assert mean_wind_direction([5, 5], [90, 270]) is None
    assert mean_wind_direction([0, 0], [10, 20]) is None
    assert mean_wind_direction([None, 3, -2, 4], [10, None, 20, 180]) == 180.0
    assert mean_wind_direction([2, 3], [None, 45]) == 45.0
    with pytest.raises(ValueError):
        mean_wind_direction([1, 2], [3])


def test_wind_chill():
    assert wind_chill(-10, 30) == pytest.approx(-19.5, abs=0.05)
    assert wind_chill(0, 20) == pytest.approx(-5.2, abs=0.05)
    assert wind_chill(10, 10) == pytest.approx(8.6, abs=0.05)
    assert wind_chill(12, 30) == 12.0
    assert wind_chill(-5, 4.8) == -5.0
    assert isinstance(wind_chill(-5, 4.0), float)
    assert wind_chill(-5, 4.81) != -5.0


def test_degree_days():
    s = {"a": {"tmean": 10.0}, "b": {"tmean": 20.5}, "c": {"tmean": None}, "d": {"tmean": 18.0}}
    assert degree_days(s) == {"hdd": 8.0, "cdd": 2.5}
    assert degree_days(s, base=15.0) == {"hdd": 5.0, "cdd": 8.5}
    assert degree_days({}) == {"hdd": 0.0, "cdd": 0.0}
    assert degree_days({"x": {"tmean": 12.5}}, base=20) == {"hdd": 7.5, "cdd": 0.0}


def test_summary_feeds_degree_days():
    rows = [R("2024-01-01T00:00", 6.0), R("2024-01-01T12:00", 10.0),
            R("2024-01-02T00:00", 30.0), R("2024-01-02T12:00", 20.0)]
    dd = degree_days(daily_summary(rows))
    assert dd == {"hdd": 10.0, "cdd": 7.0}
