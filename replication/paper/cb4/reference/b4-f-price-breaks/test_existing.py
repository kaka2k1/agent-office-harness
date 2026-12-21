import pytest

from pricing import format_cents, line_total, order_total, price_table, quote, unit_price

PRICES = {"bolt": 100, "nut": 50, "gear": 1000}


def test_unit_price():
    assert unit_price(PRICES, "bolt") == 100
    with pytest.raises(KeyError):
        unit_price(PRICES, "zzz")


def test_line_total():
    assert line_total(PRICES, "gear", 3) == 3000
    for bad in (0, -1, 1.5):
        with pytest.raises(ValueError):
            line_total(PRICES, "bolt", bad)


def test_order_total():
    assert order_total(PRICES, [("bolt", 6), ("nut", 2), ("bolt", 5)]) == 1200
    assert order_total(PRICES, []) == 0
    with pytest.raises(KeyError):
        order_total(PRICES, [("bolt", 1), ("zzz", 1)])
    with pytest.raises(ValueError):
        order_total(PRICES, [("bolt", 1), ("nut", 0)])


def test_quote():
    q = quote(PRICES, [("nut", 4), ("gear", 1)])
    assert q["lines"] == [{"sku": "nut", "qty": 4, "unit_price": 50, "total": 200},
                          {"sku": "gear", "qty": 1, "unit_price": 1000, "total": 1000}]
    assert q["total"] == 1200


def test_table_and_format():
    assert price_table(PRICES) == [("bolt", 100), ("gear", 1000), ("nut", 50)]
    assert format_cents(1205) == "12.05"
    assert format_cents(-5) == "-0.05"
