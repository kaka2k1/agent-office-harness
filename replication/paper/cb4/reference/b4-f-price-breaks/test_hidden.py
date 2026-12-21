import pytest

import pricing
from pricing import line_total, order_total, quote, unit_price

PRICES = {"bolt": 100, "nut": 50, "gear": 1000}
BREAKS = {"bolt": [(100, 70), (10, 90), (50, 80)], "ghost": [(5, 1)]}


def test_unit_price_break_boundaries():
    assert unit_price(PRICES, "bolt", 1, BREAKS) == 100
    assert unit_price(PRICES, "bolt", 9, BREAKS) == 100
    assert unit_price(PRICES, "bolt", 10, BREAKS) == 90
    assert unit_price(PRICES, "bolt", 49, BREAKS) == 90
    assert unit_price(PRICES, "bolt", 50, BREAKS) == 80
    assert unit_price(PRICES, "bolt", 100, BREAKS) == 70
    assert unit_price(PRICES, "bolt", 10 ** 6, BREAKS) == 70


def test_unit_price_defaults_and_other_skus():
    assert unit_price(PRICES, "bolt") == 100
    assert unit_price(PRICES, "bolt", breaks=BREAKS) == 100
    assert unit_price(PRICES, "gear", 500, BREAKS) == 1000
    assert unit_price(PRICES, "nut", 500, None) == 50


def test_unit_price_errors():
    with pytest.raises(KeyError):
        unit_price(PRICES, "ghost", 10, BREAKS)
    with pytest.raises(ValueError):
        unit_price(PRICES, "bolt", 0, BREAKS)
    with pytest.raises(ValueError):
        unit_price(PRICES, "bolt", -3)


def test_line_total_applies_break_to_all_units():
    assert line_total(PRICES, "bolt", 50, BREAKS) == 4000      # not marginal pricing
    assert line_total(PRICES, "bolt", 49, BREAKS) == 49 * 90
    assert line_total(PRICES, "bolt", 100, BREAKS) == 7000
    assert line_total(PRICES, "bolt", 5, BREAKS) == 500
    assert line_total(PRICES, "bolt", 50) == 5000
    with pytest.raises(ValueError):
        line_total(PRICES, "bolt", 0, BREAKS)


def test_order_total_aggregates_same_sku():
    lines = [("bolt", 6), ("nut", 2), ("bolt", 5)]
    assert order_total(PRICES, lines, BREAKS) == 11 * 90 + 100
    assert order_total(PRICES, lines) == 1200
    assert order_total(PRICES, lines, {}) == 1200
    assert order_total(PRICES, [("bolt", 5), ("bolt", 5)], BREAKS) == 900


def test_order_total_empty_and_other_sku_unaffected():
    assert order_total(PRICES, [], BREAKS) == 0
    assert order_total(PRICES, [("gear", 20), ("nut", 100)], BREAKS) == 25000


def test_order_validation_before_pricing():
    with pytest.raises(KeyError):
        order_total(PRICES, [("bolt", 10), ("zzz", 1)], BREAKS)
    with pytest.raises(ValueError):
        order_total(PRICES, [("bolt", 10), ("nut", 0)], BREAKS)
    with pytest.raises(ValueError):
        quote(PRICES, [("bolt", 10), ("nut", -1)], BREAKS)


def test_quote_with_breaks():
    q = quote(PRICES, [("bolt", 6), ("nut", 2), ("bolt", 5)], BREAKS)
    assert q["lines"] == [
        {"sku": "bolt", "qty": 6, "unit_price": 90, "total": 540},
        {"sku": "nut", "qty": 2, "unit_price": 50, "total": 100},
        {"sku": "bolt", "qty": 5, "unit_price": 90, "total": 450},
    ]
    assert q["total"] == 1090
    assert q["saved"] == 110


def test_quote_without_breaks_saves_nothing():
    q = quote(PRICES, [("nut", 4), ("gear", 1)])
    assert q["total"] == 1200 and q["saved"] == 0
    assert q["lines"][0] == {"sku": "nut", "qty": 4, "unit_price": 50, "total": 200}
    q2 = quote(PRICES, [("bolt", 2)], {"bolt": [(10, 1)]})
    assert q2["total"] == 200 and q2["saved"] == 0


def test_next_break():
    assert pricing.next_break(BREAKS, "bolt", 1) == (9, 90)
    assert pricing.next_break(BREAKS, "bolt", 10) == (40, 80)
    assert pricing.next_break(BREAKS, "bolt", 49) == (1, 80)
    assert pricing.next_break(BREAKS, "bolt", 50) == (50, 70)
    assert pricing.next_break(BREAKS, "bolt", 100) is None
    assert pricing.next_break(BREAKS, "gear", 1) is None
    assert pricing.next_break(None, "bolt", 1) is None
