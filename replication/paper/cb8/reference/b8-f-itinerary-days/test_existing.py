import pytest

import itinerary as m

ACTS = [
    {"name": "Museum", "minutes": 90},
    {"name": "Lunch", "minutes": 60},
    {"name": "Walk", "minutes": 45},
    {"name": "Show", "minutes": 120},
]


def test_time_helpers():
    assert m.parse_hhmm("09:30") == 570
    assert m.parse_hhmm("24:00") == 1440
    for bad in ("9:30", "25:00", "24:01", "10:60", "abc", "10-30"):
        with pytest.raises(ValueError):
            m.parse_hhmm(bad)
    assert m.fmt_hhmm(0) == "00:00" and m.fmt_hhmm(1440) == "24:00"
    with pytest.raises(ValueError):
        m.fmt_hhmm(1441)


def test_plan_day_back_to_back():
    day = m.plan_day(ACTS[:3])
    assert day == [
        {"name": "Museum", "start": "09:00", "end": "10:30"},
        {"name": "Lunch", "start": "10:30", "end": "11:30"},
        {"name": "Walk", "start": "11:30", "end": "12:15"},
    ]
    assert m.plan_day([], "08:00") == []


def test_plan_day_midnight_limit():
    assert m.plan_day([{"name": "Late", "minutes": 120}], "22:00")[0]["end"] == "24:00"
    with pytest.raises(ValueError):
        m.plan_day([{"name": "Late", "minutes": 121}], "22:00")
    with pytest.raises(ValueError):
        m.plan_day([{"name": "Zero", "minutes": 0}])


def test_day_summary():
    s = m.day_summary(m.plan_day(ACTS[:3]))
    assert s == {"count": 3, "busy_minutes": 195, "gap_minutes": 0, "first_start": "09:00", "last_end": "12:15"}
    assert m.day_summary([])["count"] == 0


def test_plan_trip_splits_by_per_day():
    days = m.plan_trip(ACTS, per_day=3)
    assert [len(d) for d in days] == [3, 1]
    assert days[1][0] == {"name": "Show", "start": "09:00", "end": "11:00"}
    assert [len(d) for d in m.plan_trip(ACTS, per_day=2, start="10:00")] == [2, 2]
    assert m.plan_trip([]) == []
    with pytest.raises(ValueError):
        m.plan_trip(ACTS, per_day=0)


def test_trip_summary_and_render():
    days = m.plan_trip(ACTS, per_day=3)
    assert m.trip_summary(days) == {"days": 2, "activities": 4, "busy_minutes": 315, "gap_minutes": 0}
    assert m.render_trip(ACTS, per_day=3) == [
        "Day 1: 09:00-10:30 Museum; 10:30-11:30 Lunch; 11:30-12:15 Walk",
        "Day 2: 09:00-11:00 Show",
    ]
