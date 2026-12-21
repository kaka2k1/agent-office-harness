import datetime

import pytest

from service import add_months, awards_due, completed_service, is_anniversary, next_milestone, years_of_service

D = datetime.date


def test_add_months_clamps_to_month_end():
    assert add_months(D(2020, 1, 31), 1) == D(2020, 2, 29)
    assert add_months(D(2021, 1, 31), 1) == D(2021, 2, 28)
    assert add_months(D(2020, 1, 30), 3) == D(2020, 4, 30)
    assert add_months(D(2020, 1, 31), 3) == D(2020, 4, 30)
    assert add_months(D(2020, 2, 29), 12) == D(2021, 2, 28)
    assert add_months(D(2020, 2, 29), 48) == D(2024, 2, 29)
    assert add_months(D(2020, 11, 15), 3) == D(2021, 2, 15)
    assert add_months(D(2020, 5, 31), 0) == D(2020, 5, 31)


def test_completed_service_basic():
    assert completed_service(D(2020, 3, 15), D(2020, 3, 15)) == (0, 0, 0)
    assert completed_service(D(2020, 3, 15), D(2023, 5, 20)) == (3, 2, 5)
    assert completed_service(D(2020, 3, 15), D(2021, 3, 14)) == (0, 11, 27)
    assert completed_service(D(2020, 3, 15), D(2021, 3, 15)) == (1, 0, 0)


def test_completed_service_month_end_hire():
    assert completed_service(D(2020, 1, 31), D(2020, 2, 29)) == (0, 1, 0)
    assert completed_service(D(2020, 1, 31), D(2020, 2, 28)) == (0, 0, 28)
    assert completed_service(D(2020, 1, 31), D(2020, 3, 30)) == (0, 1, 30)
    assert completed_service(D(2020, 1, 31), D(2020, 4, 30)) == (0, 3, 0)
    assert completed_service(D(2020, 1, 30), D(2020, 4, 30)) == (0, 3, 0)


def test_completed_service_leap_day_hire():
    assert completed_service(D(2020, 2, 29), D(2021, 2, 27)) == (0, 11, 29)
    assert completed_service(D(2020, 2, 29), D(2021, 2, 28)) == (1, 0, 0)
    assert completed_service(D(2020, 2, 29), D(2024, 2, 28)) == (3, 11, 30)
    assert completed_service(D(2020, 2, 29), D(2024, 2, 29)) == (4, 0, 0)


def test_completed_service_before_hire():
    with pytest.raises(ValueError):
        completed_service(D(2020, 3, 15), D(2020, 3, 14))


def test_years_of_service():
    assert years_of_service(D(2018, 6, 30), D(2023, 6, 29)) == 4
    assert years_of_service(D(2018, 6, 30), D(2023, 6, 30)) == 5
    assert years_of_service(D(2016, 2, 29), D(2023, 2, 28)) == 7
    assert years_of_service(D(2016, 2, 29), D(2023, 2, 27)) == 6
    assert years_of_service(D(2000, 1, 1), D(2025, 12, 31)) == 25


def test_next_milestone_strictly_after():
    h = D(2020, 7, 31)
    assert next_milestone(h, D(2021, 7, 30)) == (1, D(2021, 7, 31))
    assert next_milestone(h, D(2021, 7, 31)) == (5, D(2025, 7, 31))
    assert next_milestone(h, D(2025, 7, 31)) == (10, D(2030, 7, 31))
    assert next_milestone(h, D(2020, 7, 31)) == (1, D(2021, 7, 31))


def test_next_milestone_none_and_custom():
    h = D(2000, 1, 15)
    assert next_milestone(h, D(2025, 1, 15)) is None
    assert next_milestone(h, D(2024, 12, 31)) == (25, D(2025, 1, 15))
    assert next_milestone(h, D(2002, 1, 1), milestones=(10, 3, 3, 1)) == (3, D(2003, 1, 15))
    assert next_milestone(h, D(2002, 1, 1), milestones=()) is None


def test_next_milestone_leap_hire():
    h = D(2016, 2, 29)
    assert next_milestone(h, D(2020, 6, 1)) == (5, D(2021, 2, 28))
    assert next_milestone(h, D(2021, 2, 27)) == (5, D(2021, 2, 28))
    assert next_milestone(h, D(2021, 2, 28)) == (10, D(2026, 2, 28))


def test_awards_due_inclusive_bounds():
    h = D(2015, 3, 31)
    assert awards_due(h, D(2020, 3, 31), D(2020, 3, 31)) == [(5, D(2020, 3, 31))]
    assert awards_due(h, D(2020, 3, 1), D(2020, 3, 31)) == [(5, D(2020, 3, 31))]
    assert awards_due(h, D(2020, 3, 31), D(2020, 12, 31)) == [(5, D(2020, 3, 31))]
    assert awards_due(h, D(2020, 4, 1), D(2020, 12, 31)) == []


def test_awards_due_multiple_sorted_unique():
    h = D(2000, 6, 15)
    r = awards_due(h, D(2000, 1, 1), D(2030, 1, 1), milestones=(10, 1, 5, 5))
    assert r == [(1, D(2001, 6, 15)), (5, D(2005, 6, 15)), (10, D(2010, 6, 15))]
    assert awards_due(h, D(2001, 6, 15), D(2005, 6, 14)) == [(1, D(2001, 6, 15))]
    with pytest.raises(ValueError):
        awards_due(h, D(2002, 1, 2), D(2002, 1, 1))


def test_is_anniversary():
    assert is_anniversary(D(2020, 5, 17), D(2021, 5, 17))
    assert not is_anniversary(D(2020, 5, 17), D(2020, 5, 17))
    assert not is_anniversary(D(2020, 5, 17), D(2021, 5, 18))
    assert is_anniversary(D(2020, 2, 29), D(2021, 2, 28))
    assert is_anniversary(D(2020, 2, 29), D(2024, 2, 29))
    assert not is_anniversary(D(2020, 2, 29), D(2024, 2, 28))
    assert is_anniversary(D(2019, 1, 31), D(2022, 1, 31))
