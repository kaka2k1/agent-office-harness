import pytest

import irrigation as m
from irrigation import format_plan, plan_day, plan_week, total_minutes

ZONES = {
    "lawn": {"minutes": 30, "days": [0, 2, 4]},
    "beds": {"minutes": 15, "days": [0, 3]},
    "pots": {"minutes": 10, "days": list(range(7))},
}


def test_priority_order():
    z = {"a": {"minutes": 10, "days": [0], "priority": 0},
         "b": {"minutes": 10, "days": [0], "priority": 5},
         "c": {"minutes": 10, "days": [0], "priority": 5},
         "d": {"minutes": 10, "days": [0], "priority": -1}}
    assert [p[0] for p in plan_day(z, 0)] == ["b", "c", "a", "d"]
    assert plan_day(z, 0)[0] == ("b", "05:00", "05:10")
    assert [p[0] for p in plan_day(ZONES, 0)] == ["beds", "lawn", "pots"]


def test_rain_skip_threshold_inclusive():
    assert plan_day(ZONES, 0, rain_mm=5, skip_mm=5) == []
    assert plan_day(ZONES, 0, rain_mm=9.9, skip_mm=5) == []
    assert plan_day(ZONES, 0, rain_mm=4.9, skip_mm=5) != []
    assert plan_day(ZONES, 0, rain_mm=50) == plan_day(ZONES, 0)       # skip_mm None -> rain ignored
    assert plan_day(ZONES, 0, start="23:59", rain_mm=5, skip_mm=5) == []   # no overflow error when skipped


def test_rain_scaling_rounds_half_up():
    z = {"a": {"minutes": 15, "days": [0]}, "b": {"minutes": 10, "days": [0]}, "c": {"minutes": 1, "days": [0]}}
    # rain 5 of 10 -> factor 0.5: a 7.5 -> 8, b 5, c 0.5 -> 1
    p = plan_day(z, 0, rain_mm=5, skip_mm=10)
    assert p == [("a", "05:00", "05:08"), ("b", "05:08", "05:13"), ("c", "05:13", "05:14")]
    # rain 8 of 10 -> factor 0.2: a 3, b 2, c 0.2 -> 0 dropped
    p = plan_day(z, 0, rain_mm=8, skip_mm=10)
    assert p == [("a", "05:00", "05:03"), ("b", "05:03", "05:05")]


def test_rain_zero_keeps_minutes_exactly():
    assert plan_day(ZONES, 0, rain_mm=0, skip_mm=7) == plan_day(ZONES, 0)


def test_budget_truncates_first_overflowing_zone():
    # order beds(15), lawn(30), pots(10); budget 40 -> beds 15, lawn 25 (truncated), pots dropped
    assert plan_day(ZONES, 0, max_minutes=40) == [("beds", "05:00", "05:15"), ("lawn", "05:15", "05:40")]
    assert plan_day(ZONES, 0, max_minutes=15) == [("beds", "05:00", "05:15")]
    assert plan_day(ZONES, 0, max_minutes=0) == []
    assert plan_day(ZONES, 0, max_minutes=1000) == plan_day(ZONES, 0)
    assert plan_day(ZONES, 0, max_minutes=55) == plan_day(ZONES, 0)


def test_budget_follows_priority_and_applies_after_rain():
    z = {"big": {"minutes": 40, "days": [0], "priority": 1}, "small": {"minutes": 20, "days": [0]}}
    assert plan_day(z, 0, max_minutes=50) == [("big", "05:00", "05:40"), ("small", "05:40", "05:50")]
    # rain halves first: big 20, small 10 (total 30) -> budget 25 truncates small to 5
    assert plan_day(z, 0, rain_mm=1, skip_mm=2, max_minutes=25) == [("big", "05:00", "05:20"), ("small", "05:20", "05:25")]


def test_validation_errors():
    with pytest.raises(ValueError):
        plan_day(ZONES, 0, rain_mm=-1)
    with pytest.raises(ValueError):
        plan_day(ZONES, 0, skip_mm=0)
    with pytest.raises(ValueError):
        plan_day(ZONES, 0, skip_mm=-3)
    with pytest.raises(ValueError):
        plan_day(ZONES, 0, max_minutes=-1)
    with pytest.raises(ValueError):
        plan_day(ZONES, 0, start="23:30")
    # overflow is evaluated on the final (reduced) plan
    assert plan_day(ZONES, 0, start="23:30", max_minutes=30) == [("beds", "23:30", "23:45"), ("lawn", "23:45", "24:00")]


def test_week_with_rain_dict():
    wk = plan_week(ZONES, rain={0: 5, 2: 1}, skip_mm=5)
    assert wk[0] == []
    assert wk[1] == [("pots", "05:00", "05:10")]
    # day 2: factor 0.8 -> lawn 24, pots 8
    assert wk[2] == [("lawn", "05:00", "05:24"), ("pots", "05:24", "05:32")]
    wk2 = plan_week(ZONES, start="06:00", max_minutes=20)
    assert wk2[0] == [("beds", "06:00", "06:15"), ("lawn", "06:15", "06:20")]
    assert wk2[1] == [("pots", "06:00", "06:10")]


def test_totals_and_saved():
    assert total_minutes(ZONES) == 55 + 10 + 40 + 25 + 40 + 10 + 10
    base = total_minutes(ZONES)
    assert total_minutes(ZONES, rain={0: 5}, skip_mm=5) == base - 55
    assert total_minutes(ZONES, max_minutes=10) == 70
    assert m.minutes_saved(ZONES, {0: 5}, 5) == 55
    assert m.minutes_saved(ZONES, {}, 5) == 0
    assert total_minutes(ZONES, {0: 5}, 5, 20) == 90
    assert m.minutes_saved(ZONES, {0: 5}, 5, max_minutes=20) == 100


def test_format_plan_with_adjustments():
    p = plan_day(ZONES, 0, max_minutes=20)
    assert format_plan(p) == ["05:00-05:15 beds (15 min)", "05:15-05:20 lawn (5 min)"]
