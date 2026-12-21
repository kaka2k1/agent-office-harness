import pytest

from streaks import current_streak, is_active, longest_streak, streak_runs, summary

DAYS = ["2024-03-01", "2024-03-02", "2024-03-03", "2024-03-05", "2024-03-06", "2024-03-06", "2024-03-09"]


def test_runs():
    assert streak_runs(DAYS) == [("2024-03-01", "2024-03-03", 3), ("2024-03-05", "2024-03-06", 2),
                                 ("2024-03-09", "2024-03-09", 1)]
    assert streak_runs([]) == []
    assert streak_runs(["2024-02-28", "2024-03-01", "2024-02-29"]) == [("2024-02-28", "2024-03-01", 3)]


def test_longest_and_future_cut():
    assert longest_streak(DAYS) == 3
    assert longest_streak([]) == 0
    assert longest_streak(DAYS, today="2024-03-02") == 2


def test_is_active_and_current():
    assert is_active(DAYS, "2024-03-09") and is_active(DAYS, "2024-03-10")
    assert not is_active(DAYS, "2024-03-11")
    assert current_streak(["2024-03-05", "2024-03-06"], "2024-03-07") == 2
    assert current_streak(["2024-03-05", "2024-03-06"], "2024-03-08") == 0
    assert current_streak(DAYS, "2024-03-06") == 2
    assert current_streak([], "2024-03-06") == 0


def test_summary_ignores_future_days():
    assert summary(DAYS, "2024-03-06") == {"current": 2, "longest": 3, "active_days": 5}
    assert summary(DAYS, "2024-03-31") == {"current": 0, "longest": 3, "active_days": 6}


def test_bad_date():
    with pytest.raises(ValueError):
        streak_runs(["2024-13-01"])
