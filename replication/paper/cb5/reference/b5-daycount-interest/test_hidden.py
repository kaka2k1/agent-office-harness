from datetime import date

import pytest

from interest import (accrued_interest, balance_timeline, days_between,
                      interest_on_balances, year_fraction)

D = date


def test_days_between():
    assert days_between(D(2024, 1, 1), D(2024, 3, 1)) == 60
    assert days_between(D(2023, 1, 1), D(2024, 1, 1)) == 365
    assert days_between(D(2024, 5, 5), D(2024, 5, 5)) == 0
    with pytest.raises(ValueError):
        days_between(D(2024, 5, 6), D(2024, 5, 5))


def test_year_fraction_act():
    assert year_fraction(D(2024, 1, 1), D(2024, 1, 31), "ACT/360") == pytest.approx(30 / 360)
    assert year_fraction(D(2024, 1, 1), D(2024, 1, 31)) == pytest.approx(30 / 365)
    assert year_fraction(D(2024, 1, 1), D(2024, 1, 31), "ACT/365") == pytest.approx(30 / 365)


def test_year_fraction_30_360_caps_both_days():
    assert year_fraction(D(2024, 1, 1), D(2024, 1, 31), "30/360") == pytest.approx(29 / 360)
    assert year_fraction(D(2023, 1, 31), D(2023, 2, 28), "30/360") == pytest.approx(28 / 360)
    assert year_fraction(D(2024, 3, 31), D(2024, 4, 30), "30/360") == pytest.approx(30 / 360)
    assert year_fraction(D(2024, 1, 31), D(2024, 3, 31), "30/360") == pytest.approx(60 / 360)
    assert year_fraction(D(2023, 1, 1), D(2024, 1, 1), "30/360") == pytest.approx(1.0)


def test_accrued_interest_bases():
    p = 100000
    assert accrued_interest(p, 5, D(2024, 1, 1), D(2024, 1, 31), "ACT/365") == 411
    assert accrued_interest(p, 5, D(2024, 1, 1), D(2024, 1, 31), "ACT/360") == 417
    assert accrued_interest(p, 5, D(2024, 1, 1), D(2024, 1, 31), "30/360") == 403
    assert accrued_interest(p, 5, D(2023, 1, 31), D(2023, 2, 28), "30/360") == 389
    assert accrued_interest(p, 5, D(2024, 3, 31), D(2024, 4, 30), "30/360") == 417


def test_accrued_interest_half_up_and_zero():
    # 100 * 5% * 180/360 = 2.5 -> 3 (half up)
    assert accrued_interest(100, 5, D(2024, 1, 1), D(2024, 7, 1), "30/360") == 3
    assert accrued_interest(0, 5, D(2024, 1, 1), D(2024, 7, 1)) == 0
    assert accrued_interest(100000, 0, D(2024, 1, 1), D(2024, 7, 1)) == 0
    assert accrued_interest(100000, 5, D(2024, 1, 1), D(2024, 1, 1)) == 0
    assert accrued_interest(100000, 0.35, D(2023, 1, 1), D(2024, 1, 1), "ACT/365") == 350
    assert isinstance(accrued_interest(1000, 3, D(2024, 1, 1), D(2024, 2, 1)), int)


def test_accrued_interest_errors():
    with pytest.raises(ValueError):
        accrued_interest(100, 5, D(2024, 1, 1), D(2024, 2, 1), "ACT/366")
    with pytest.raises(ValueError):
        accrued_interest(100, 5, D(2024, 2, 1), D(2024, 1, 1))
    with pytest.raises(ValueError):
        accrued_interest(-1, 5, D(2024, 1, 1), D(2024, 2, 1))
    with pytest.raises(ValueError):
        accrued_interest(1, -5, D(2024, 1, 1), D(2024, 2, 1))
    with pytest.raises(ValueError):
        year_fraction(D(2024, 2, 1), D(2024, 1, 1), "30/360")


def test_balance_timeline_basic_and_merge():
    ev = [(D(2024, 1, 16), 50000), (D(2024, 1, 1), 60000), (D(2024, 1, 1), 40000)]
    assert balance_timeline(ev, D(2024, 1, 31)) == [
        (D(2024, 1, 1), D(2024, 1, 16), 100000),
        (D(2024, 1, 16), D(2024, 1, 31), 150000),
    ]
    assert balance_timeline([], D(2024, 1, 31)) == []


def test_balance_timeline_ignores_events_on_or_after_end():
    ev = [(D(2024, 1, 1), 1000), (D(2024, 1, 31), 99999), (D(2024, 2, 5), 5)]
    assert balance_timeline(ev, D(2024, 1, 31)) == [(D(2024, 1, 1), D(2024, 1, 31), 1000)]
    assert balance_timeline([(D(2024, 1, 31), 5)], D(2024, 1, 31)) == []


def test_interest_single_deposit():
    ev = [(D(2024, 1, 1), 100000)]
    assert interest_on_balances(ev, 5, D(2024, 1, 31)) == 411
    assert interest_on_balances(ev, 5, D(2024, 1, 31), "ACT/360") == 417
    assert interest_on_balances([], 5, D(2024, 1, 31)) == 0


def test_interest_rounds_once_at_the_end():
    ev = [(D(2024, 1, 1), 100000), (D(2024, 1, 16), 50000)]
    # 205.479 + 308.219 = 513.698 -> 514 (rounding each segment would give 513)
    assert interest_on_balances(ev, 5, D(2024, 1, 31)) == 514
    assert interest_on_balances(list(reversed(ev)), 5, D(2024, 1, 31)) == 514


def test_interest_overdraft_earns_nothing():
    ev = [(D(2024, 1, 1), 100000), (D(2024, 1, 11), -150000), (D(2024, 1, 21), 100000)]
    # 136.986 (100000 for 10 days) + 0 (overdrawn) + 68.493 (50000 for 10 days) = 205.479 -> 205
    assert interest_on_balances(ev, 5, D(2024, 1, 31)) == 205
    assert interest_on_balances([(D(2024, 1, 1), -5000)], 5, D(2024, 1, 31)) == 0


def test_interest_event_on_end_date_is_ignored():
    ev = [(D(2024, 1, 1), 100000), (D(2024, 1, 31), 900000)]
    assert interest_on_balances(ev, 5, D(2024, 1, 31)) == 411
