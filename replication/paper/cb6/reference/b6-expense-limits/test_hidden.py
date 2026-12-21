import pytest

from expenses import check_report, totals_by_category

P = {"daily_caps": {"meal": 6000, "taxi": 4000}, "monthly_caps": {"meal": 10000},
     "receipt_required_over": 2500, "forbidden": ["alcohol"]}


def item(i, day, cat, amount, receipt=True):
    return {"id": i, "date": day, "category": cat, "amount": amount, "has_receipt": receipt}


def test_all_within_limits():
    items = [item("m1", "2026-02-01", "meal", 2000), item("t1", "2026-02-01", "taxi", 3000),
             item("h1", "2026-02-01", "hotel", 20000)]
    r = check_report(items, P)
    assert r["approved"] == ["m1", "t1", "h1"]
    assert r["violations"] == []
    assert r["reimbursable_total"] == 25000
    assert r["per_item"] == {"m1": 2000, "t1": 3000, "h1": 20000}


def test_receipt_threshold_is_strict():
    r = check_report([item("a", "2026-02-01", "misc", 2500, receipt=False),
                      item("b", "2026-02-01", "misc", 2501, receipt=False),
                      {"id": "c", "date": "2026-02-01", "category": "misc", "amount": 3000}], P)
    assert r["approved"] == ["a"]
    assert r["violations"] == [("b", "no_receipt"), ("c", "no_receipt")]
    assert r["per_item"] == {"a": 2500, "b": 0, "c": 0}
    assert r["reimbursable_total"] == 2500


def test_forbidden_category_is_never_paid():
    r = check_report([item("a", "2026-02-01", "alcohol", 1000), item("b", "2026-02-01", "meal", 1000)], P)
    assert r["violations"] == [("a", "forbidden")]
    assert r["approved"] == ["b"]
    assert r["reimbursable_total"] == 1000


def test_daily_cap_partial_in_input_order():
    items = [item("m1", "2026-02-01", "meal", 4000), item("m2", "2026-02-01", "meal", 4000),
             item("m3", "2026-02-02", "meal", 3000)]
    r = check_report(items, P)
    assert r["per_item"] == {"m1": 4000, "m2": 2000, "m3": 3000}
    assert r["approved"] == ["m1", "m3"]
    assert r["violations"] == [("m2", "over_daily_cap")]
    assert r["reimbursable_total"] == 9000


def test_caps_are_per_category():
    items = [item("m1", "2026-02-01", "meal", 6000), item("t1", "2026-02-01", "taxi", 4000),
             item("t2", "2026-02-01", "taxi", 1, receipt=False)]
    r = check_report(items, P)
    assert r["violations"] == [("t2", "over_daily_cap")]
    assert r["per_item"] == {"m1": 6000, "t1": 4000, "t2": 0}


def test_rejected_items_do_not_consume_cap():
    items = [item("m1", "2026-02-01", "meal", 5000, receipt=False), item("m2", "2026-02-01", "meal", 6000)]
    r = check_report(items, P)
    assert r["violations"] == [("m1", "no_receipt")]
    assert r["per_item"] == {"m1": 0, "m2": 6000}
    r2 = check_report([item("a", "2026-02-01", "alcohol", 3000), item("m", "2026-02-01", "meal", 6000)], P)
    assert r2["per_item"] == {"a": 0, "m": 6000}


def test_monthly_cap_applies_after_daily_cap():
    items = [item("m1", "2026-02-01", "meal", 6000), item("m2", "2026-02-02", "meal", 6000),
             item("m3", "2026-02-03", "meal", 3000)]
    r = check_report(items, P)
    assert r["per_item"] == {"m1": 6000, "m2": 4000, "m3": 0}
    assert r["violations"] == [("m2", "over_monthly_cap"), ("m3", "over_monthly_cap")]
    assert r["reimbursable_total"] == 10000


def test_monthly_cap_counts_what_was_actually_paid():
    items = [item("m1", "2026-02-01", "meal", 9000), item("m2", "2026-02-02", "meal", 6000),
             item("m3", "2026-02-03", "meal", 7000)]
    r = check_report(items, P)
    # m1: daily cap -> 6000 paid; m2: monthly room 10000-6000 = 4000; m3: daily 6000 then monthly room 0
    assert r["per_item"] == {"m1": 6000, "m2": 4000, "m3": 0}
    assert r["violations"] == [("m1", "over_daily_cap"), ("m2", "over_monthly_cap"),
                               ("m3", "over_daily_cap"), ("m3", "over_monthly_cap")]
    assert r["approved"] == []


def test_month_boundary_resets_monthly_cap():
    items = [item("a", "2026-01-31", "meal", 6000), item("b", "2026-01-30", "meal", 4000),
             item("c", "2026-02-01", "meal", 6000)]
    r = check_report(items, P)
    assert r["per_item"] == {"a": 6000, "b": 4000, "c": 6000}
    assert r["violations"] == []


def test_totals_by_category_sorted_and_includes_zero():
    items = [item("a", "2026-02-01", "taxi", 1000), item("b", "2026-02-01", "alcohol", 500),
             item("c", "2026-02-01", "meal", 2000), item("d", "2026-02-02", "taxi", 900)]
    t = totals_by_category(items, P)
    assert t == {"alcohol": 0, "meal": 2000, "taxi": 1900}
    assert list(t) == ["alcohol", "meal", "taxi"]


def test_validation_and_empty_policy():
    with pytest.raises(ValueError):
        check_report([item("a", "2026-02-01", "meal", 0)], P)
    with pytest.raises(ValueError):
        check_report([item("a", "2026-02-01", "meal", 100), item("a", "2026-02-02", "meal", 100)], P)
    r = check_report([item("a", "2026-02-01", "meal", 99999, receipt=False)], {})
    assert r["approved"] == ["a"] and r["reimbursable_total"] == 99999
    assert check_report([], P) == {"approved": [], "violations": [], "per_item": {}, "reimbursable_total": 0}
