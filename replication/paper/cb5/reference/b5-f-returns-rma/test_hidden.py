import pytest

from returns import batch_summary, process_return, refund_amount, refund_by_sku, refundable


def item(sku, price, qty=1, cond="new", cat="toys", **kw):
    d = {"sku": sku, "category": cat, "price_cents": price, "qty": qty, "condition": cond}
    d.update(kw)
    return d


FEES = {"opened": 15, "damaged": 100, "used": 25}
WINDOWS = {"electronics": 14, "grocery": 0, "furniture": 90}


def test_defaults_unchanged():
    a = item("A", 1999, 2, "opened")
    assert refund_amount(a, 10) == 3998
    assert process_return([a], 10) == {"refund_cents": 3998, "refunded": ["A"], "rejected": [], "fee_cents": 0}
    assert refundable(a, 30) and not refundable(a, 31)


def test_windows_override_inclusive():
    e = item("E", 100, cat="electronics")
    assert refundable(e, 14, windows=WINDOWS) and not refundable(e, 15, windows=WINDOWS)
    assert refundable(e, 14, 30, WINDOWS)
    f = item("F", 100, cat="furniture")
    assert refundable(f, 90, windows=WINDOWS) and not refundable(f, 91, windows=WINDOWS)
    assert refundable(f, 91, 100)  # the plain window 100 covers day 91


def test_window_zero_and_other_categories_fall_back():
    g = item("G", 100, cat="grocery")
    assert refundable(g, 0, windows=WINDOWS) and not refundable(g, 1, windows=WINDOWS)
    t = item("T", 100, cat="toys")
    assert refundable(t, 30, windows=WINDOWS) and not refundable(t, 31, windows=WINDOWS)
    assert refundable(t, 45, 60, WINDOWS)
    nocat = {"sku": "N", "price_cents": 100, "qty": 1}
    assert refundable(nocat, 30, windows=WINDOWS) and not refundable(nocat, 31, windows=WINDOWS)


def test_final_sale_beats_windows():
    s = item("S", 100, cat="furniture", final_sale=True)
    assert not refundable(s, 1, windows=WINDOWS)
    assert refund_amount(s, 1, fees=FEES, windows=WINDOWS) == 0


def test_fee_rounding_half_up_per_line():
    assert refund_amount(item("A", 1999, 2, "opened"), 5, fees=FEES) == 3998 - 600      # 599.7 -> 600
    assert refund_amount(item("B", 10, 1, "used"), 5, fees=FEES) == 10 - 3              # 2.5 -> 3
    assert refund_amount(item("C", 20, 1, "used"), 5, fees=FEES) == 20 - 5              # 5.0
    assert refund_amount(item("D", 3, 1, "opened"), 5, fees=FEES) == 3                  # 0.45 -> 0
    assert refund_amount(item("E", 10, 1, "opened"), 5, fees=FEES) == 10 - 2            # 1.5 -> 2


def test_unknown_condition_and_missing_condition_have_no_fee():
    assert refund_amount(item("A", 500, cond="refurbished"), 1, fees=FEES) == 500
    assert refund_amount({"sku": "A", "price_cents": 500, "qty": 2}, 1, fees=FEES) == 1000
    assert refund_amount(item("A", 500, cond="opened"), 1, fees=None) == 500


def test_fee_100_percent_is_refunded_with_zero():
    r = process_return([item("D", 700, 1, "damaged"), item("X", 100, final_sale=True)], 3, fees=FEES)
    assert r["refund_cents"] == 0 and r["refunded"] == ["D"] and r["rejected"] == ["X"] and r["fee_cents"] == 700


def test_process_return_fee_total_is_sum_of_line_fees():
    items = [item("A", 5, 5, "used"), item("B", 5, 5, "used"), item("C", 1000, 1, "opened", cat="electronics")]
    r = process_return(items, 20, fees=FEES, windows=WINDOWS)
    # lines A,B: gross 25 -> fee 6.25 -> 6 each; C is outside its 14-day window
    assert r["fee_cents"] == 12 and r["refund_cents"] == 2 * 19 and r["refunded"] == ["A", "B"] and r["rejected"] == ["C"]
    r2 = process_return(items, 20, 30, FEES, WINDOWS)
    assert r2 == r


def test_batch_summary_with_fees_and_windows():
    returns = [
        {"id": 1, "days_since": 5, "items": [item("A", 1999, 2, "opened"), item("B", 5000, 1, "new", cat="electronics")]},
        {"id": 2, "days_since": 20, "items": [item("C", 1000, 1, "damaged", cat="electronics"), item("D", 400, 1, "used")]},
    ]
    s = batch_summary(returns, fees=FEES, windows=WINDOWS)
    assert s["orders"] == 2 and s["rejected_items"] == 1
    assert s["fees_cents"] == 600 + 100 and s["refund_cents"] == (3998 - 600) + 5000 + (400 - 100)
    plain = batch_summary(returns)
    assert plain["fees_cents"] == 0 and plain["rejected_items"] == 0 and plain["refund_cents"] == 3998 + 5000 + 1000 + 400


def test_refund_by_sku_with_fees_and_windows():
    items = [item("A", 1999, 2, "opened"), item("E", 1000, 1, "used", cat="electronics"), item("A", 10, 1, "used")]
    assert refund_by_sku(items, 20, fees=FEES, windows=WINDOWS) == {"A": (3998 - 600) + (10 - 3), "E": 0}
    assert refund_by_sku(items, 20) == {"A": 3998 + 10, "E": 1000}
    assert refund_by_sku(items, 10, 30, FEES, WINDOWS) == {"A": 3405, "E": 750}


def test_invalid_fee_percent_raises():
    with pytest.raises(ValueError):
        refund_amount(item("A", 100, cond="opened"), 1, fees={"opened": 101})
    with pytest.raises(ValueError):
        process_return([item("A", 100, cond="opened")], 1, fees={"opened": -1})
