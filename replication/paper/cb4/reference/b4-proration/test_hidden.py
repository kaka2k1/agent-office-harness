from datetime import date

import pytest

from proration import (cancel_refund, days_in_month, first_invoice, is_leap,
                       next_renewal, plan_change_due, prorated_charge)


def test_is_leap_century_rules():
    assert is_leap(2024) and is_leap(2000)
    assert not is_leap(1900) and not is_leap(2100) and not is_leap(2023)


def test_days_in_month():
    assert days_in_month(2023, 1) == 31
    assert days_in_month(2023, 4) == 30
    assert days_in_month(2023, 2) == 28
    assert days_in_month(2024, 2) == 29
    assert days_in_month(2100, 2) == 28
    assert days_in_month(2000, 2) == 29
    with pytest.raises(ValueError):
        days_in_month(2023, 13)
    with pytest.raises(ValueError):
        days_in_month(2023, 0)


def test_prorated_first_day_is_full_month():
    assert prorated_charge(1000, date(2023, 6, 1)) == 1000
    assert prorated_charge(3000, date(2024, 2, 1)) == 3000


def test_prorated_start_day_counts_as_used():
    # 21 of 30 days (10th..30th inclusive) -> 700
    assert prorated_charge(1000, date(2023, 6, 10)) == 700
    # last day of month: exactly 1 day
    assert prorated_charge(1000, date(2023, 6, 30)) == 33
    # leap February: 15th..29th = 15 days of 29
    assert prorated_charge(3000, date(2024, 2, 15)) == 1552


def test_prorated_half_up():
    assert prorated_charge(1, date(2023, 6, 16)) == 1       # 15/30 = 0.5 -> 1
    assert prorated_charge(999, date(2023, 6, 10)) == 699   # 699.3
    assert prorated_charge(1, date(2023, 6, 17)) == 0       # 14/30 = 0.47


def test_prorated_negative_price():
    with pytest.raises(ValueError):
        prorated_charge(-1, date(2023, 6, 1))


def test_cancel_refund_excludes_cancel_day():
    assert cancel_refund(1000, date(2023, 6, 30)) == 0
    assert cancel_refund(1000, date(2023, 6, 1)) == 967     # 29/30
    assert cancel_refund(3000, date(2024, 2, 15)) == 1448   # 14/29
    assert cancel_refund(1000, date(2023, 6, 15)) == 500    # 15/30


def test_cancel_refund_negative_price():
    with pytest.raises(ValueError):
        cancel_refund(-5, date(2023, 6, 1))


def test_plan_change_due_upgrade_and_downgrade():
    assert plan_change_due(1000, 3000, date(2023, 6, 16)) == 1000
    assert plan_change_due(3000, 1000, date(2023, 6, 16)) == -1000
    assert plan_change_due(1000, 1000, date(2023, 6, 16)) == 0


def test_plan_change_rounds_each_side_separately():
    # new: 7/30*1001 = 233.57 -> 234 ; old: 7/30*3 = 0.7 -> 1
    assert plan_change_due(3, 1001, date(2023, 6, 24)) == 233


def test_first_invoice_no_trial():
    r = first_invoice(1000, date(2023, 6, 10))
    assert r == {"billing_start": date(2023, 6, 10), "amount": 700}


def test_first_invoice_trial_crosses_month():
    r = first_invoice(1000, date(2023, 6, 20), 14)
    assert r["billing_start"] == date(2023, 7, 4)
    assert r["amount"] == 903       # 28 of 31 days
    r = first_invoice(1000, date(2023, 12, 25), 7)
    assert r == {"billing_start": date(2024, 1, 1), "amount": 1000}
    with pytest.raises(ValueError):
        first_invoice(1000, date(2023, 6, 20), -1)


def test_next_renewal():
    assert next_renewal(date(2023, 6, 10)) == date(2023, 7, 1)
    assert next_renewal(date(2023, 12, 31)) == date(2024, 1, 1)
