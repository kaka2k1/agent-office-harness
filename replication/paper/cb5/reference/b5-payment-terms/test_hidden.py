from datetime import date

import pytest

from terms import (amount_due, annualized_cost, best_pay_date, discount_amount,
                   discount_deadline, due_date, is_late, parse_terms)

D = date


def test_parse_terms_forms():
    assert parse_terms("net 30") == {"discount_pct": None, "discount_days": None, "net_days": 30, "eom": False}
    assert parse_terms("2/10 net 30") == {"discount_pct": 2, "discount_days": 10, "net_days": 30, "eom": False}
    assert parse_terms("1.5/10 NET 45 EOM") == {"discount_pct": 1.5, "discount_days": 10, "net_days": 45, "eom": True}
    assert parse_terms("  Net 15 eom ") == {"discount_pct": None, "discount_days": None, "net_days": 15, "eom": True}


@pytest.mark.parametrize("bad", ["", "30", "net", "net x", "2/10", "2-10 net 30", "2/30 net 30", "2/40 net 30",
                                 "0/10 net 30", "100/10 net 30", "net 30 days"])
def test_parse_terms_invalid(bad):
    with pytest.raises(ValueError):
        parse_terms(bad)


def test_due_date_plain():
    assert due_date(D(2024, 1, 15), parse_terms("net 30")) == D(2024, 2, 14)
    assert due_date(D(2024, 2, 1), parse_terms("net 30")) == D(2024, 3, 2)     # leap year
    assert due_date(D(2024, 12, 20), parse_terms("2/10 net 30")) == D(2025, 1, 19)
    assert due_date(D(2024, 5, 5), parse_terms("net 0")) == D(2024, 5, 5)


def test_due_date_eom_counts_from_month_end():
    assert due_date(D(2024, 1, 15), parse_terms("net 30 EOM")) == D(2024, 3, 1)       # Jan 31 + 30
    assert due_date(D(2024, 4, 10), parse_terms("net 15 EOM")) == D(2024, 5, 15)      # Apr 30 + 15
    assert due_date(D(2023, 2, 1), parse_terms("net 10 EOM")) == D(2023, 3, 10)       # Feb 28 + 10
    assert due_date(D(2024, 1, 31), parse_terms("net 5 EOM")) == D(2024, 2, 5)        # already month end


def test_due_date_eom_in_december():
    assert due_date(D(2024, 12, 15), parse_terms("net 30 EOM")) == D(2025, 1, 30)
    assert due_date(D(2024, 12, 31), parse_terms("net 10 EOM")) == D(2025, 1, 10)


def test_discount_deadline():
    assert discount_deadline(D(2024, 1, 15), parse_terms("2/10 net 30")) == D(2024, 1, 25)
    assert discount_deadline(D(2024, 1, 15), parse_terms("net 30")) is None
    assert discount_deadline(D(2024, 1, 15), parse_terms("2/10 net 30 EOM")) == D(2024, 2, 10)
    assert discount_deadline(D(2024, 12, 5), parse_terms("1/15 net 45 EOM")) == D(2025, 1, 15)


def test_discount_amount_half_up():
    t = parse_terms("2/10 net 30")
    assert discount_amount(10000, t) == 200
    assert discount_amount(125, t) == 3          # 2.5 -> 3
    assert discount_amount(124, t) == 2          # 2.48
    assert discount_amount(75, parse_terms("1/10 net 30")) == 1   # 0.75
    assert discount_amount(50, parse_terms("1/10 net 30")) == 1   # 0.5 -> 1
    assert discount_amount(10000, parse_terms("net 30")) == 0


def test_amount_due_deadline_inclusive():
    t = parse_terms("2/10 net 30")
    inv = D(2024, 3, 1)
    assert amount_due(10000, inv, D(2024, 3, 1), t) == 9800
    assert amount_due(10000, inv, D(2024, 3, 11), t) == 9800     # last discount day
    assert amount_due(10000, inv, D(2024, 3, 12), t) == 10000
    assert amount_due(10000, inv, D(2024, 3, 31), t) == 10000


def test_amount_due_half_up_and_no_discount_terms():
    assert amount_due(125, D(2024, 3, 1), D(2024, 3, 2), parse_terms("2/10 net 30")) == 122
    assert amount_due(10000, D(2024, 3, 1), D(2024, 3, 2), parse_terms("net 30")) == 10000
    with pytest.raises(ValueError):
        amount_due(100, D(2024, 3, 2), D(2024, 3, 1), parse_terms("net 30"))


def test_is_late():
    t = parse_terms("net 30")
    assert is_late(D(2024, 1, 1), D(2024, 1, 31), t) is False       # due Jan 31
    assert is_late(D(2024, 1, 1), D(2024, 2, 1), t) is True
    assert is_late(D(2024, 12, 20), D(2025, 1, 19), parse_terms("net 30")) is False


def test_annualized_cost():
    assert annualized_cost(parse_terms("2/10 net 30")) == 37.24
    assert annualized_cost(parse_terms("1/10 net 30")) == 18.43
    assert annualized_cost(parse_terms("2/10 net 60")) == 14.9
    assert annualized_cost(parse_terms("net 30")) is None


def test_best_pay_date():
    assert best_pay_date(D(2024, 1, 15), parse_terms("2/10 net 30")) == D(2024, 1, 25)
    assert best_pay_date(D(2024, 1, 15), parse_terms("net 30")) == D(2024, 2, 14)
    assert best_pay_date(D(2024, 12, 10), parse_terms("net 30 EOM")) == D(2025, 1, 30)
