import datetime

import pytest

from contracts import (add_months, current_term, due_notices, effective_end, notice_deadline, status,
                       term_end, terms)

D = datetime.date


def mk(cid="C1", start=D(2025, 1, 1), term=12, auto=True, renew=12, notice=30):
    return {"id": cid, "start": start, "term_months": term, "auto_renew": auto, "renewal_months": renew,
            "notice_days": notice}


def test_add_months():
    assert add_months(D(2025, 1, 31), 1) == D(2025, 2, 28)
    assert add_months(D(2024, 1, 31), 1) == D(2024, 2, 29)
    assert add_months(D(2025, 11, 30), 3) == D(2026, 2, 28)
    assert add_months(D(2025, 5, 15), 12) == D(2026, 5, 15)


def test_term_end():
    assert term_end(D(2025, 1, 1), 12) == D(2025, 12, 31)
    assert term_end(D(2025, 1, 31), 1) == D(2025, 2, 27)
    assert term_end(D(2025, 3, 15), 6) == D(2025, 9, 14)
    assert term_end(D(2024, 2, 29), 12) == D(2025, 2, 27)


def test_terms_chain_auto_renew():
    c = mk(term=12, renew=6)
    assert terms(c, D(2025, 1, 1)) == [(D(2025, 1, 1), D(2025, 12, 31))]
    assert terms(c, D(2026, 1, 1)) == [(D(2025, 1, 1), D(2025, 12, 31)), (D(2026, 1, 1), D(2026, 6, 30))]
    assert terms(c, D(2026, 7, 1))[-1] == (D(2026, 7, 1), D(2026, 12, 31))
    assert terms(c, D(2024, 12, 31)) == []


def test_terms_chain_with_month_end_start():
    c = mk(start=D(2025, 1, 31), term=1, renew=1)
    ts = terms(c, D(2025, 4, 1))
    assert ts == [(D(2025, 1, 31), D(2025, 2, 27)), (D(2025, 2, 28), D(2025, 3, 27)), (D(2025, 3, 28), D(2025, 4, 27))]


def test_terms_no_auto_renew():
    c = mk(auto=False)
    assert terms(c, D(2030, 1, 1)) == [(D(2025, 1, 1), D(2025, 12, 31))]


def test_current_term():
    c = mk(term=12, renew=12)
    assert current_term(c, D(2025, 1, 1)) == (D(2025, 1, 1), D(2025, 12, 31))
    assert current_term(c, D(2025, 12, 31)) == (D(2025, 1, 1), D(2025, 12, 31))
    assert current_term(c, D(2026, 1, 1)) == (D(2026, 1, 1), D(2026, 12, 31))
    assert current_term(c, D(2024, 12, 31)) is None
    n = mk(auto=False)
    assert current_term(n, D(2025, 12, 31)) is not None
    assert current_term(n, D(2026, 1, 1)) is None


def test_notice_deadline():
    assert notice_deadline(D(2025, 12, 31), 30) == D(2025, 12, 1)
    assert notice_deadline(D(2025, 3, 1), 0) == D(2025, 3, 1)
    assert notice_deadline(D(2025, 3, 1), 60) == D(2024, 12, 31)


def test_status_progression():
    c = mk(notice=30)
    assert status(c, D(2024, 12, 31)) == "pending"
    assert status(c, D(2025, 1, 1)) == "active"
    assert status(c, D(2025, 11, 30)) == "active"
    assert status(c, D(2025, 12, 1)) == "expiring"
    assert status(c, D(2025, 12, 31)) == "expiring"
    assert status(c, D(2026, 1, 1)) == "active"


def test_status_no_auto_renew():
    c = mk(auto=False, notice=30)
    assert status(c, D(2025, 12, 1)) == "expiring"
    assert status(c, D(2025, 12, 31)) == "expiring"
    assert status(c, D(2026, 1, 1)) == "expired"
    assert status(c, D(2024, 1, 1)) == "pending"


def test_effective_end_on_time():
    c = mk(notice=30)
    assert effective_end(c, D(2025, 6, 1)) == D(2025, 12, 31)
    assert effective_end(c, D(2025, 12, 1)) == D(2025, 12, 31)
    assert effective_end(c, D(2025, 1, 1)) == D(2025, 12, 31)


def test_effective_end_late_notice_rolls_to_next_term():
    c = mk(notice=30, renew=6)
    assert effective_end(c, D(2025, 12, 2)) == D(2026, 6, 30)
    assert effective_end(c, D(2025, 12, 31)) == D(2026, 6, 30)
    # second term: starts 2026-01-01 ends 2026-06-30, deadline 2026-05-31
    assert effective_end(c, D(2026, 5, 31)) == D(2026, 6, 30)
    assert effective_end(c, D(2026, 6, 1)) == D(2026, 12, 31)


def test_effective_end_no_auto_renew_and_errors():
    n = mk(auto=False, notice=30)
    assert effective_end(n, D(2025, 12, 20)) == D(2025, 12, 31)
    assert effective_end(n, D(2025, 3, 1)) == D(2025, 12, 31)
    with pytest.raises(ValueError):
        effective_end(n, D(2026, 1, 1))
    with pytest.raises(ValueError):
        effective_end(mk(), D(2024, 12, 31))


def test_due_notices_window_inclusive_sorted():
    cs = [
        mk("B", start=D(2025, 1, 1), notice=30),          # deadline 2025-12-01
        mk("A", start=D(2025, 1, 1), notice=30),          # same deadline
        mk("C", start=D(2025, 1, 10), notice=10),         # end 2026-01-09 -> 2025-12-30
        mk("D", start=D(2025, 3, 1), notice=0),           # end 2026-02-28 -> 2026-02-28
        mk("E", start=D(2026, 6, 1), notice=5),           # not started
        mk("F", start=D(2024, 1, 1), auto=False, notice=30),  # expired
    ]
    assert due_notices(cs, D(2025, 11, 1), 30) == [("A", D(2025, 12, 1)), ("B", D(2025, 12, 1))]
    assert due_notices(cs, D(2025, 11, 1), 29) == []
    assert due_notices(cs, D(2025, 12, 1), 0) == [("A", D(2025, 12, 1)), ("B", D(2025, 12, 1))]
    assert due_notices(cs, D(2025, 11, 1), 60) == [("A", D(2025, 12, 1)), ("B", D(2025, 12, 1)), ("C", D(2025, 12, 30))]
    assert due_notices(cs, D(2025, 12, 2), 0) == []


def test_due_notices_skips_passed_and_includes_non_renewing():
    cs = [mk("N", start=D(2025, 1, 1), auto=False, notice=30), mk("R", start=D(2025, 1, 1), notice=30)]
    assert due_notices(cs, D(2025, 12, 5), 365) == []
    assert due_notices(cs, D(2025, 6, 1), 200) == [("N", D(2025, 12, 1)), ("R", D(2025, 12, 1))]
    assert due_notices([], D(2025, 6, 1), 200) == []
