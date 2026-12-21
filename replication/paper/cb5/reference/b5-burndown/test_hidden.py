import pytest

from burndown import (first_zero_day, ideal_burndown, remaining_by_day, sprints_to_finish,
                      status, velocity)


def test_ideal_burndown():
    assert ideal_burndown(30, 4) == [30, 22.5, 15, 7.5, 0]
    assert ideal_burndown(10, 3) == [10, 6.67, 3.33, 0]
    assert ideal_burndown(0, 2) == [0, 0, 0]
    assert ideal_burndown(5, 1) == [5, 0]
    with pytest.raises(ValueError):
        ideal_burndown(10, 0)
    with pytest.raises(ValueError):
        ideal_burndown(-1, 3)


def test_remaining_basic_same_day_counts():
    got = remaining_by_day(20, [(1, 3), (2, 5), (4, 4)], 5)
    assert got == [20, 17, 12, 12, 8, 8]


def test_remaining_multiple_entries_same_day_and_unsorted():
    got = remaining_by_day(10, [(3, 2), (1, 1), (3, 3)], 3)
    assert got == [10, 9, 9, 4]


def test_remaining_added_scope():
    got = remaining_by_day(10, [(1, 4), (3, 2)], 4, added=[(2, 5)])
    assert got == [10, 6, 11, 9, 9]


def test_remaining_never_negative():
    assert remaining_by_day(5, [(1, 3), (2, 4)], 3) == [5, 2, 0, 0]
    assert remaining_by_day(5, [(1, 8), (2, 1)], 2, added=[(2, 4)]) == [5, 0, 0]


def test_remaining_ignores_entries_after_last_day_and_validates():
    assert remaining_by_day(10, [(2, 3), (9, 5)], 3) == [10, 10, 7, 7]
    assert remaining_by_day(0, [], 2) == [0, 0, 0]
    with pytest.raises(ValueError):
        remaining_by_day(10, [(0, 3)], 3)
    with pytest.raises(ValueError):
        remaining_by_day(10, [], 3, added=[(-1, 3)])
    with pytest.raises(ValueError):
        remaining_by_day(10, [], 0)


def test_velocity_uses_last_window():
    assert velocity([10, 20, 30, 40], 2) == 35
    assert velocity([10, 20, 30, 40]) == 30        # default window 3: 20, 30, 40
    assert velocity([5, 10], 3) == 7.5
    assert velocity([], 3) == 0.0
    assert velocity([4], 1) == 4
    with pytest.raises(ValueError):
        velocity([1, 2], 0)


def test_sprints_to_finish():
    assert sprints_to_finish(30, 10) == 3
    assert sprints_to_finish(31, 10) == 4
    assert sprints_to_finish(1, 100) == 1
    assert sprints_to_finish(0, 10) == 0
    assert sprints_to_finish(-5, 10) == 0
    assert sprints_to_finish(0, 0) == 0
    assert sprints_to_finish(7, 0) is None
    assert sprints_to_finish(7, 2.5) == 3


def test_status_exact_comparison():
    # total 30 over 4 days; ideal at day 2 = 15
    assert status(30, [(1, 10), (2, 6)], 4, 2) == "ahead"      # remaining 14
    assert status(30, [(1, 10), (2, 5)], 4, 2) == "on_track"   # remaining 15
    assert status(30, [(1, 10), (2, 4)], 4, 2) == "behind"     # remaining 16
    assert status(10, [], 3, 0) == "on_track"
    assert status(10, [(1, 3)], 3, 1) == "behind"              # 7 > 6.67
    assert status(10, [(1, 4)], 3, 1) == "ahead"               # 6 < 6.67


def test_status_uses_original_total_and_validates():
    # scope added: remaining 12 at day 2 vs ideal of ORIGINAL total (10 over 4 days) = 5
    assert status(10, [(1, 3)], 4, 2, added=[(2, 5)]) == "behind"
    with pytest.raises(ValueError):
        status(10, [], 3, 4)
    with pytest.raises(ValueError):
        status(10, [], 3, -1)


def test_first_zero_day():
    assert first_zero_day(5, [(1, 2), (3, 3)], 4) == 3
    assert first_zero_day(5, [(1, 2)], 4) is None
    assert first_zero_day(5, [(1, 9), (2, 1)], 3, added=[(2, 1)]) == 1
    assert first_zero_day(0, [], 3) == 1
