import pytest

import itinerary as m

ACTS = [
    {"name": "Museum", "minutes": 90},
    {"name": "Lunch", "minutes": 60},
    {"name": "Walk", "minutes": 45},
]


def acts(*pairs):
    return [{"name": n, "minutes": mm} for n, mm in pairs]


def test_defaults_unchanged():
    day = m.plan_day(ACTS)
    assert [(e["start"], e["end"]) for e in day] == [("09:00", "10:30"), ("10:30", "11:30"), ("11:30", "12:15")]
    assert [len(d) for d in m.plan_trip(ACTS + ACTS, per_day=3)] == [3, 3]
    assert m.render_trip(ACTS, 2) == ["Day 1: 09:00-10:30 Museum; 10:30-11:30 Lunch", "Day 2: 09:00-09:45 Walk"]


def test_buffer_between_activities_only():
    day = m.plan_day(ACTS, "09:00", 15)
    assert [(e["start"], e["end"]) for e in day] == [("09:00", "10:30"), ("10:45", "11:45"), ("12:00", "12:45")]
    s = m.day_summary(day)
    assert s["busy_minutes"] == 195 and s["gap_minutes"] == 30
    assert s["first_start"] == "09:00" and s["last_end"] == "12:45"
    one = m.plan_day(ACTS[:1], "09:00", buffer=30)
    assert (one[0]["start"], one[0]["end"]) == ("09:00", "10:30")
    assert m.plan_day([], "09:00", 30) == []


def test_day_end_is_inclusive_in_plan_day():
    assert m.plan_day(ACTS, "09:00", 15, "12:45")[-1]["end"] == "12:45"
    with pytest.raises(ValueError):
        m.plan_day(ACTS, "09:00", 15, "12:44")
    with pytest.raises(ValueError):
        m.plan_day(ACTS, "09:00", buffer=15, day_end="12:00")
    assert m.plan_day(ACTS, day_end="12:15")[-1]["end"] == "12:15"


def test_plan_trip_overflows_to_next_day_with_buffer():
    a = acts(("A", 120), ("B", 120), ("C", 120), ("D", 120), ("E", 60))
    days = m.plan_trip(a, per_day=10, start="09:00", buffer=30, day_end="17:00")
    assert [[(e["name"], e["start"], e["end"]) for e in d] for d in days] == [
        [("A", "09:00", "11:00"), ("B", "11:30", "13:30"), ("C", "14:00", "16:00")],
        [("D", "09:00", "11:00"), ("E", "11:30", "12:30")],
    ]


def test_activity_ending_exactly_at_day_end_fits_and_buffer_not_carried_over():
    a = acts(("X", 240), ("Y", 210), ("Z", 1))
    days = m.plan_trip(a, 5, "09:00", 30, "17:00")
    assert [[(e["name"], e["start"], e["end"]) for e in d] for d in days] == [
        [("X", "09:00", "13:00"), ("Y", "13:30", "17:00")],
        [("Z", "09:00", "09:01")],
    ]
    # one minute longer does not fit any more
    days = m.plan_trip(acts(("X", 240), ("Y", 211)), 5, "09:00", 30, "17:00")
    assert [len(d) for d in days] == [1, 1]
    assert days[1][0]["start"] == "09:00"


def test_per_day_limit_and_day_end_both_apply():
    a = acts(("A", 30), ("B", 30), ("C", 30), ("D", 30), ("E", 30))
    days = m.plan_trip(a, per_day=2, day_end="23:00")
    assert [len(d) for d in days] == [2, 2, 1]
    days = m.plan_trip(a, per_day=4, start="09:00", buffer=0, day_end="10:00")
    assert [len(d) for d in days] == [2, 2, 1]
    assert days[1][0]["start"] == "09:00"


def test_activity_longer_than_the_day_window_is_error():
    assert m.plan_trip(acts(("Big", 480)), 3, "09:00", 0, "17:00")[0][0]["end"] == "17:00"
    with pytest.raises(ValueError):
        m.plan_trip(acts(("Big", 481)), 3, "09:00", 0, "17:00")
    with pytest.raises(ValueError):
        m.plan_trip(acts(("A", 60), ("Big", 481)), 3, "09:00", 0, "17:00")
    with pytest.raises(ValueError):
        m.plan_trip(acts(("A", 60), ("Big", 600)), 3, "09:00", 10, "17:00")


def test_without_day_end_midnight_is_still_an_error_and_never_overflows():
    a = acts(("A", 300), ("B", 300), ("C", 200))
    with pytest.raises(ValueError):
        m.plan_trip(a, per_day=3, start="20:00")
    days = m.plan_trip(a, per_day=3, start="09:00", buffer=30)
    assert [len(d) for d in days] == [3]
    assert [e["start"] for e in days[0]] == ["09:00", "14:30", "20:00"]
    with pytest.raises(ValueError):
        m.plan_trip(a, per_day=3, start="12:00", buffer=30)


def test_trip_summary_counts_buffers_as_gaps():
    a = acts(("A", 120), ("B", 120), ("C", 120), ("D", 120), ("E", 60))
    days = m.plan_trip(a, 10, "09:00", 30, "17:00")
    assert m.trip_summary(days) == {"days": 2, "activities": 5, "busy_minutes": 540, "gap_minutes": 90}


def test_render_trip_with_buffer_and_day_end():
    a = acts(("A", 120), ("B", 120), ("C", 120), ("D", 120), ("E", 60))
    assert m.render_trip(a, 10, "09:00", 30, "17:00") == [
        "Day 1: 09:00-11:00 A; 11:30-13:30 B; 14:00-16:00 C",
        "Day 2: 09:00-11:00 D; 11:30-12:30 E",
    ]
    assert m.render_trip([], 3, "09:00", 10, "18:00") == []
    assert m.render_trip(a, per_day=2, buffer=15, day_end="18:00")[0] == "Day 1: 09:00-11:00 A; 11:15-13:15 B"


def test_invalid_buffer_and_day_end():
    with pytest.raises(ValueError):
        m.plan_day(ACTS, buffer=-1)
    with pytest.raises(ValueError):
        m.plan_trip(ACTS, buffer=-5)
    with pytest.raises(ValueError):
        m.render_trip(ACTS, buffer=-5)
    with pytest.raises(ValueError):
        m.plan_trip(ACTS, day_end="25:00")
    with pytest.raises(ValueError):
        m.plan_day(ACTS, day_end="6pm")
