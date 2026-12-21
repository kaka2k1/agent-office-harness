import pytest

from loans import days_late, due_date, fine_cents, member_fines, overdue_report

POLICY = {"dvd": {"days": 7, "rate_cents": 100, "cap_cents": 500}, "book": {"cap_cents": 100}, "tool": {"days": 3}}

L_BOOK = {"item": "Dune", "member": "M1", "out": "2024-03-01", "returned": "2024-03-20", "category": "book"}
L_DVD = {"item": "Heat", "member": "M2", "out": "2024-03-01", "returned": None, "category": "dvd"}
L_PLAIN = {"item": "Emma", "member": "M1", "out": "2024-03-01", "returned": "2024-03-20"}
L_TOOL = {"item": "Drill", "member": "M3", "out": "2024-03-01", "returned": "2024-03-05", "category": "tool"}
L_OTHER = {"item": "Map", "member": "M3", "out": "2024-03-01", "returned": "2024-03-20", "category": "map"}
ALL = [L_BOOK, L_DVD, L_PLAIN, L_TOOL, L_OTHER]
TODAY = "2024-03-10"


def test_defaults_unchanged():
    assert due_date("2024-03-01") == "2024-03-15"
    assert days_late(L_BOOK, TODAY) == 5
    assert fine_cents(L_BOOK, TODAY) == 125
    assert member_fines(ALL, TODAY) == {"M1": 250, "M2": 0, "M3": 125}


def test_category_days_in_days_late():
    assert days_late(L_DVD, TODAY, policy=POLICY) == 2          # due 03-08
    assert days_late(L_DVD, TODAY) == 0                          # no policy: 14 days
    assert days_late(L_TOOL, TODAY, 14, POLICY) == 1             # due 03-04, returned 03-05
    assert days_late(L_OTHER, TODAY, 10, POLICY) == 9            # unknown category -> loan_days arg


def test_category_rate_and_fallbacks():
    assert fine_cents(L_DVD, TODAY, policy=POLICY) == 200
    assert fine_cents(L_TOOL, TODAY, rate_cents=40, policy=POLICY) == 40   # rate falls back to argument
    assert fine_cents(L_PLAIN, TODAY, policy=POLICY) == 125                # no category -> scalars, no cap
    assert fine_cents(L_OTHER, TODAY, policy=POLICY) == 125                # category not in policy


def test_cap_applies_per_loan_and_is_inclusive():
    assert fine_cents(L_BOOK, TODAY, policy=POLICY) == 100                 # 125 capped to 100
    exact = {"item": "x", "member": "M", "out": "2024-03-01", "returned": "2024-03-19", "category": "book"}
    assert fine_cents(exact, TODAY, policy=POLICY) == 100                  # 4 days * 25 == cap
    long_dvd = dict(L_DVD, returned="2024-04-30")
    assert fine_cents(long_dvd, TODAY, policy=POLICY) == 500


def test_grace_not_subtracted_once_exceeded():
    assert fine_cents(L_PLAIN, TODAY, grace_days=2) == 125                 # 5 late > 2 -> full 5 days
    assert fine_cents(L_DVD, TODAY, policy=POLICY, grace_days=2) == 0      # 2 late <= 2
    assert fine_cents(L_DVD, TODAY, policy=POLICY, grace_days=1) == 200    # 2 late > 1 -> 2 * 100


def test_grace_with_cap_combined():
    assert fine_cents(L_BOOK, TODAY, policy=POLICY, grace_days=4) == 100   # 5 > 4 -> 125 -> cap 100
    assert fine_cents(L_BOOK, TODAY, policy=POLICY, grace_days=5) == 0


def test_member_fines_with_policy_and_grace():
    assert member_fines(ALL, TODAY, policy=POLICY) == {"M1": 100 + 125, "M2": 200, "M3": 25 + 125}
    assert member_fines(ALL, TODAY, 25, 14, POLICY, 1) == {"M1": 225, "M2": 200, "M3": 125}
    assert member_fines(ALL, TODAY, policy=POLICY, grace_days=2) == {"M1": 225, "M2": 0, "M3": 125}


def test_overdue_report_policy():
    unreturned = [
        {"item": "Zed", "member": "A", "out": "2024-03-01", "category": "dvd"},
        {"item": "Abe", "member": "B", "out": "2024-03-01", "returned": None, "category": "dvd"},
        {"item": "Cat", "member": "C", "out": "2024-02-20"},
        {"item": "Fine", "member": "D", "out": "2024-03-05"},
        L_BOOK,
    ]
    rows = overdue_report(unreturned, TODAY, policy=POLICY)
    assert [r["item"] for r in rows] == ["Cat", "Abe", "Zed"]
    assert rows[0] == {"item": "Cat", "member": "C", "days_late": 5, "fine_cents": 125}
    assert rows[1]["days_late"] == 2 and rows[1]["fine_cents"] == 200


def test_overdue_report_grace_reports_real_days_late():
    loans = [{"item": "A", "member": "m", "out": "2024-03-01", "category": "dvd"},
             {"item": "B", "member": "m", "out": "2024-02-20"}]
    rows = overdue_report(loans, TODAY, policy=POLICY, grace_days=2)
    assert rows == [{"item": "B", "member": "m", "days_late": 5, "fine_cents": 125}]
    assert overdue_report(loans, TODAY, 25, 14, POLICY, 5) == []


def test_negative_grace_raises():
    with pytest.raises(ValueError):
        fine_cents(L_BOOK, TODAY, grace_days=-1)
    with pytest.raises(ValueError):
        member_fines(ALL, TODAY, grace_days=-2)
    with pytest.raises(ValueError):
        overdue_report(ALL, TODAY, grace_days=-1)
