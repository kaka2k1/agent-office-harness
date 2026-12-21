import pytest

from refund import Order, allocate_discount

LINES = [{"sku": "a", "qty": 3, "unit_cents": 333}, {"sku": "b", "qty": 2, "unit_cents": 500}]


def make(**kw):
    args = dict(discount_cents=100, shipping_cents=500, delivered_on="2026-03-01")
    args.update(kw)
    return Order(LINES, **args)


def test_allocate_discount_largest_remainder():
    assert allocate_discount(100, [1000, 1000, 1000]) == [34, 33, 33]
    assert allocate_discount(3, [1, 1, 2]) == [1, 1, 1]
    assert allocate_discount(5, [10, 10, 20]) == [1, 1, 3]
    assert allocate_discount(10, [500, 300, 200]) == [5, 3, 2]
    assert allocate_discount(0, [5, 5]) == [0, 0]
    assert allocate_discount(100, [999, 1000]) == [50, 50]


def test_allocate_discount_errors_and_zero_total():
    assert allocate_discount(0, [0, 0]) == [0, 0]
    with pytest.raises(ValueError):
        allocate_discount(-1, [10])
    with pytest.raises(ValueError):
        allocate_discount(11, [5, 5])
    assert allocate_discount(10, [5, 5]) == [5, 5]


def test_line_net_includes_remainder_cent():
    o = make()
    assert o.line_net("a") == 999 - 50
    assert o.line_net("b") == 1000 - 50
    assert o.outstanding() == {"a": 3, "b": 2}


def test_order_validation():
    with pytest.raises(ValueError):
        Order(LINES + [{"sku": "a", "qty": 1, "unit_cents": 1}])
    with pytest.raises(ValueError):
        Order([{"sku": "a", "qty": 0, "unit_cents": 1}])
    with pytest.raises(ValueError):
        Order([{"sku": "a", "qty": 1, "unit_cents": -1}])
    with pytest.raises(ValueError):
        Order(LINES, discount_cents=5000)


def test_partial_returns_sum_exactly_to_line_net():
    o = make()
    r1 = o.process_return("2026-03-05", [("a", 1, False)], "changed_mind")
    r2 = o.process_return("2026-03-05", [("a", 1, False)], "changed_mind")
    r3 = o.process_return("2026-03-06", [("a", 1, False)], "changed_mind")
    assert (r1["items"], r2["items"], r3["items"]) == (316, 316, 317)
    assert r1["items"] + r2["items"] + r3["items"] == 949


def test_fee_half_up_and_waived_when_defective():
    o = make()
    r = o.process_return("2026-03-05", [("b", 2, True)], "changed_mind")
    assert r == {"items": 950, "fee": 143, "shipping": 0, "total": 807}   # 142.5 -> 143
    o2 = make()
    r = o2.process_return("2026-03-05", [("b", 2, True)], "defective")
    assert r["fee"] == 0 and r["total"] == 950
    o3 = make()
    r = o3.process_return("2026-03-05", [("a", 1, True), ("b", 1, False)], "wrong_item")
    assert r["items"] == 316 + 475 and r["fee"] == 47        # 316 * 15% = 47.4 -> 47


def test_shipping_refunded_once_on_completing_return():
    o = make()
    r1 = o.process_return("2026-03-05", [("b", 2, True)], "changed_mind")
    r2 = o.process_return("2026-03-06", [("a", 1, False)], "changed_mind")
    assert r2 == {"items": 316, "fee": 0, "shipping": 0, "total": 316}
    r3 = o.process_return("2026-03-07", [("a", 2, False)], "wrong_item")
    assert r3 == {"items": 633, "fee": 0, "shipping": 500, "total": 1133}
    assert o.outstanding() == {"a": 0, "b": 0}
    assert o.total_refunded == r1["total"] + r2["total"] + r3["total"]


def test_no_shipping_when_completing_return_is_changed_mind():
    o = make()
    r = o.process_return("2026-03-05", [("a", 3, False), ("b", 2, False)], "changed_mind")
    assert r["shipping"] == 0 and r["items"] == 1899
    o = make()
    r = o.process_return("2026-03-05", [("a", 3, False), ("b", 2, False)], "defective")
    assert r["shipping"] == 500 and r["total"] == 1899 + 500


def test_window_boundaries():
    o = make()
    assert o.process_return("2026-03-15", [("a", 1, False)], "x")["items"] == 316      # day 14 inclusive
    with pytest.raises(ValueError):
        o.process_return("2026-03-16", [("a", 1, False)], "x")
    with pytest.raises(ValueError):
        o.process_return("2026-02-28", [("a", 1, False)], "x")
    assert o.process_return("2026-03-01", [("a", 1, False)], "x")["items"] == 316      # day 0
    o2 = make(window_days=3)
    assert o2.process_return("2026-03-04", [("b", 1, False)], "x")["items"] == 475
    with pytest.raises(ValueError):
        o2.process_return("2026-03-05", [("b", 1, False)], "x")


def test_invalid_returns_change_nothing():
    o = make()
    bad = [[], [("zzz", 1, False)], [("a", 0, False)], [("a", 4, False)], [("a", 1, False), ("a", 1, False)],
           [("b", 1, False), ("a", 9, False)]]
    for items in bad:
        with pytest.raises(ValueError):
            o.process_return("2026-03-05", items, "x")
    assert o.outstanding() == {"a": 3, "b": 2}
    assert o.total_refunded == 0
    assert o.process_return("2026-03-05", [("b", 1, False)], "x")["items"] == 475
