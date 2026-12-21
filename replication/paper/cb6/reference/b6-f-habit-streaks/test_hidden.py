import pytest

import streaks as m
from streaks import current_streak, is_active, longest_streak, streak_runs, summary

# 2024-03-04 is a Monday
MON, TUE, WED, THU, FRI, SAT, SUN = ["2024-03-%02d" % d for d in range(4, 11)]


def test_defaults_unchanged():
    days = ["2024-03-01", "2024-03-02", "2024-03-04"]
    assert streak_runs(days) == [("2024-03-01", "2024-03-02", 2), ("2024-03-04", "2024-03-04", 1)]
    assert streak_runs(days, grace=0, skip_weekdays=()) == streak_runs(days)


def test_grace_bridges_missed_days():
    days = ["2024-03-04", "2024-03-06", "2024-03-09"]    # Mon, Wed, Sat
    assert streak_runs(days, grace=1) == [("2024-03-04", "2024-03-06", 2), ("2024-03-09", "2024-03-09", 1)]
    assert streak_runs(days, grace=2) == [("2024-03-04", "2024-03-09", 3)]
    assert longest_streak(days, grace=1) == 2
    assert longest_streak(days, grace=2) == 3
    assert longest_streak(days, grace=0) == 1


def test_length_counts_only_active_days():
    days = ["2024-03-04", "2024-03-05", "2024-03-07", "2024-03-08"]
    assert streak_runs(days, grace=1) == [("2024-03-04", "2024-03-08", 4)]


def test_skip_weekdays_do_not_consume_grace():
    # Fri 8 -> Mon 11: Sat/Sun skipped, nothing missed even with grace 0
    days = ["2024-03-08", "2024-03-11"]
    assert streak_runs(days) == [("2024-03-08", "2024-03-08", 1), ("2024-03-11", "2024-03-11", 1)]
    assert streak_runs(days, skip_weekdays=(5, 6)) == [("2024-03-08", "2024-03-11", 2)]
    # Fri 8 -> Tue 12: Monday missed (1 day)
    days = ["2024-03-08", "2024-03-12"]
    assert streak_runs(days, skip_weekdays=(5, 6)) == [("2024-03-08", "2024-03-08", 1), ("2024-03-12", "2024-03-12", 1)]
    assert streak_runs(days, grace=1, skip_weekdays=[5, 6]) == [("2024-03-08", "2024-03-12", 2)]


def test_activity_on_skip_day_counts():
    days = ["2024-03-08", "2024-03-09", "2024-03-11"]
    assert streak_runs(days, skip_weekdays=(5, 6)) == [("2024-03-08", "2024-03-11", 3)]


def test_is_active_today_not_counted_as_missed():
    days = ["2024-03-04"]               # Monday
    assert is_active(days, "2024-03-04") and is_active(days, "2024-03-05")
    assert not is_active(days, "2024-03-06")
    assert is_active(days, "2024-03-06", grace=1)
    assert not is_active(days, "2024-03-07", grace=1)
    assert not is_active([], "2024-03-06", grace=5)
    assert not is_active(["2024-03-10"], "2024-03-06")       # activity only in the future


def test_is_active_with_skip_weekdays():
    days = [FRI]
    assert is_active(days, SUN, skip_weekdays=(5, 6))
    assert is_active(days, "2024-03-11", skip_weekdays=(5, 6))        # Monday: Sat/Sun between, none missed
    assert not is_active(days, "2024-03-12", skip_weekdays=(5, 6))    # Tuesday: Monday missed
    assert is_active(days, "2024-03-12", grace=1, skip_weekdays=(5, 6))


def test_current_streak_and_summary():
    days = ["2024-03-04", "2024-03-05", "2024-03-07", "2024-03-08", "2024-03-20"]
    assert current_streak(days, "2024-03-08", grace=1) == 4
    assert current_streak(days, "2024-03-09", grace=1) == 4
    assert current_streak(days, "2024-03-11", grace=1) == 0
    assert current_streak(days, "2024-03-11", grace=1, skip_weekdays=(5, 6)) == 4
    assert summary(days, "2024-03-09", grace=1) == {"current": 4, "longest": 4, "active_days": 4}
    assert summary(days, "2024-03-09") == {"current": 2, "longest": 2, "active_days": 4}
    assert summary([], "2024-03-09", grace=3) == {"current": 0, "longest": 0, "active_days": 0}


def test_validation():
    for fn in (lambda: streak_runs([], grace=-1), lambda: longest_streak([], skip_weekdays=(7,)),
               lambda: is_active([], "2024-03-01", skip_weekdays=range(7)),
               lambda: current_streak([], "2024-03-01", skip_weekdays=(-1,)),
               lambda: summary([], "2024-03-01", grace=-2)):
        with pytest.raises(ValueError):
            fn()
    assert streak_runs([], skip_weekdays=(0, 1, 2, 3, 4, 5)) == []


def test_deadline():
    assert m.deadline(["2024-03-04"], "2024-03-04") == "2024-03-05"
    assert m.deadline(["2024-03-04"], "2024-03-10", grace=2) == "2024-03-07"
    assert m.deadline([FRI], "2024-03-20", skip_weekdays=(5, 6)) == "2024-03-11"
    assert m.deadline([FRI], "2024-03-20", grace=1, skip_weekdays=(5, 6)) == "2024-03-12"
    assert m.deadline(["2024-03-10"], "2024-03-04") is None
    assert m.deadline([], "2024-03-04") is None
    d = m.deadline(["2024-03-04", "2024-03-09"], "2024-03-30", grace=1)
    assert d == "2024-03-11"
    assert is_active(["2024-03-04", "2024-03-09"], d, grace=1)
    assert not is_active(["2024-03-04", "2024-03-09"], "2024-03-12", grace=1)
