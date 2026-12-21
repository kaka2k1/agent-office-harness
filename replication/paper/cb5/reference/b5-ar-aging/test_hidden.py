from datetime import date

import pytest

from aging import (BUCKETS, aging_report, bucket_of, days_overdue, oldest_invoice,
                   overdue_share, totals_row)

D = date
NOW = D(2024, 6, 30)


def inv(i, cust, due, amount, paid=0):
    d = {"id": i, "customer": cust, "due": due, "amount": amount}
    if paid:
        d["paid"] = paid
    return d


def test_days_overdue_sign():
    assert days_overdue(D(2024, 6, 20), NOW) == 10
    assert days_overdue(NOW, NOW) == 0
    assert days_overdue(D(2024, 7, 5), NOW) == -5


@pytest.mark.parametrize("days,expected", [
    (-40, "current"), (-1, "current"), (0, "current"),
    (1, "1-30"), (30, "1-30"),
    (31, "31-60"), (60, "31-60"),
    (61, "61-90"), (90, "61-90"),
    (91, "90+"), (400, "90+"),
])
def test_bucket_boundaries(days, expected):
    assert bucket_of(days) == expected


def test_report_buckets_and_keys():
    invs = [
        inv("a", "Acme", D(2024, 7, 10), 1000),   # not due
        inv("b", "Acme", D(2024, 6, 30), 2000),   # due today -> current
        inv("c", "Acme", D(2024, 5, 31), 3000),   # 30 days
        inv("d", "Acme", D(2024, 5, 30), 4000),   # 31 days
        inv("e", "Acme", D(2024, 4, 1), 5000),    # 90 days
        inv("f", "Acme", D(2024, 3, 31), 6000),   # 91 days
    ]
    rep = aging_report(invs, NOW)
    assert rep == [{"customer": "Acme", "current": 3000, "1-30": 3000, "31-60": 4000,
                    "61-90": 5000, "90+": 6000, "total": 21000}]
    assert set(rep[0]) == {"customer", "total", *BUCKETS}


def test_partial_payment_reduces_open_amount():
    rep = aging_report([inv("a", "Bolt", D(2024, 6, 1), 10000, paid=2500)], NOW)
    assert rep[0]["1-30"] == 7500 and rep[0]["total"] == 7500


def test_fully_paid_and_overpaid_are_skipped():
    invs = [
        inv("a", "Zed", D(2024, 6, 1), 1000, paid=1000),
        inv("b", "Zed", D(2024, 6, 1), 500, paid=900),
        inv("c", "Bolt", D(2024, 6, 1), 700),
    ]
    rep = aging_report(invs, NOW)
    assert [r["customer"] for r in rep] == ["Bolt"]
    assert rep[0]["total"] == 700


def test_report_sorted_total_desc_then_name_asc():
    invs = [
        inv("1", "Delta", D(2024, 6, 1), 500),
        inv("2", "Alpha", D(2024, 6, 1), 500),
        inv("3", "Charlie", D(2024, 6, 1), 900),
        inv("4", "Bravo", D(2024, 6, 1), 500),
    ]
    assert [r["customer"] for r in aging_report(invs, NOW)] == ["Charlie", "Alpha", "Bravo", "Delta"]


def test_report_empty():
    assert aging_report([], NOW) == []
    assert totals_row([]) == {"current": 0, "1-30": 0, "31-60": 0, "61-90": 0, "90+": 0, "total": 0}


def test_totals_row():
    invs = [
        inv("1", "A", D(2024, 7, 1), 100), inv("2", "A", D(2024, 6, 1), 200),
        inv("3", "B", D(2024, 3, 1), 400), inv("4", "B", D(2024, 6, 20), 50),
    ]
    assert totals_row(aging_report(invs, NOW)) == {
        "current": 100, "1-30": 250, "31-60": 0, "61-90": 0, "90+": 400, "total": 750}


def test_oldest_invoice():
    invs = [
        inv("x9", "A", D(2024, 5, 1), 100),
        inv("x2", "A", D(2024, 5, 1), 100),
        inv("x5", "A", D(2024, 6, 1), 100),
        inv("old", "A", D(2024, 1, 1), 100, paid=100),
        inv("y1", "B", D(2024, 1, 1), 100),
    ]
    assert oldest_invoice(invs, NOW, "A") == "x2"
    assert oldest_invoice(invs, NOW, "B") == "y1"
    assert oldest_invoice(invs, NOW, "nobody") is None
    assert oldest_invoice([invs[3]], NOW, "A") is None


def test_overdue_share():
    invs = [inv("1", "A", D(2024, 7, 1), 300), inv("2", "A", D(2024, 6, 1), 100)]
    assert overdue_share(aging_report(invs, NOW)) == pytest.approx(0.25)
    assert overdue_share([]) == 0.0
