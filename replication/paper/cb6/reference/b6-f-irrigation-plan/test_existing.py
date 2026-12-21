import pytest

from irrigation import format_plan, plan_day, plan_week, to_hhmm, to_minutes, total_minutes

ZONES = {
    "lawn": {"minutes": 30, "days": [0, 2, 4]},
    "beds": {"minutes": 15, "days": [0, 3]},
    "pots": {"minutes": 10, "days": [0, 1, 2, 3, 4, 5, 6]},
}


def test_time_helpers():
    assert to_minutes("05:30") == 330
    assert to_hhmm(0) == "00:00" and to_hhmm(1439) == "23:59"


def test_plan_day_sequential_alphabetical():
    assert plan_day(ZONES, 0) == [("beds", "05:00", "05:15"), ("lawn", "05:15", "05:45"), ("pots", "05:45", "05:55")]
    assert plan_day(ZONES, 1) == [("pots", "05:00", "05:10")]
    assert plan_day(ZONES, 3, start="06:30") == [("beds", "06:30", "06:45"), ("pots", "06:45", "06:55")]


def test_overflow_and_zero_minutes():
    with pytest.raises(ValueError):
        plan_day(ZONES, 0, start="23:30")
    assert plan_day({"a": {"minutes": 0, "days": [0]}}, 0) == []
    assert plan_day({"a": {"minutes": 60, "days": [0]}}, 0, start="23:00") == [("a", "23:00", "24:00")]


def test_week_and_total():
    wk = plan_week(ZONES)
    assert sorted(wk) == [0, 1, 2, 3, 4, 5, 6]
    assert wk[6] == [("pots", "05:00", "05:10")]
    assert total_minutes(ZONES) == 55 + 10 + 40 + 25 + 40 + 10 + 10


def test_format_plan():
    assert format_plan(plan_day(ZONES, 1)) == ["05:00-05:10 pots (10 min)"]
    assert format_plan([]) == []
