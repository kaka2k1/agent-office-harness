import pytest

from orderbook import OrderBook


def T(buy, sell, price, qty):
    return {"buy_id": buy, "sell_id": sell, "price": price, "qty": qty}


def test_resting_orders_no_trade():
    ob = OrderBook()
    assert ob.submit("b1", "buy", 100, 5) == []
    assert ob.submit("s1", "sell", 105, 3) == []
    assert ob.best_bid() == 100 and ob.best_ask() == 105
    assert ob.depth("buy") == [(100, 5)]
    assert ob.depth("sell") == [(105, 3)]


def test_empty_book():
    ob = OrderBook()
    assert ob.best_bid() is None and ob.best_ask() is None
    assert ob.depth("buy") == [] and ob.depth("sell") == []


def test_trade_price_is_resting_price():
    ob = OrderBook()
    ob.submit("s1", "sell", 100, 4)
    assert ob.submit("b1", "buy", 110, 4) == [T("b1", "s1", 100, 4)]
    ob.submit("b2", "buy", 90, 4)
    assert ob.submit("s2", "sell", 80, 4) == [T("b2", "s2", 90, 4)]
    assert ob.best_bid() is None and ob.best_ask() is None


def test_equal_prices_cross():
    ob = OrderBook()
    ob.submit("s1", "sell", 100, 2)
    assert ob.submit("b1", "buy", 100, 2) == [T("b1", "s1", 100, 2)]
    ob.submit("b2", "buy", 100, 2)
    assert ob.submit("s2", "sell", 100, 2) == [T("b2", "s2", 100, 2)]


def test_time_priority_within_level():
    ob = OrderBook()
    ob.submit("s1", "sell", 100, 2)
    ob.submit("s2", "sell", 100, 2)
    ob.submit("s3", "sell", 100, 2)
    assert ob.submit("b1", "buy", 100, 3) == [T("b1", "s1", 100, 2), T("b1", "s2", 100, 1)]
    assert ob.depth("sell") == [(100, 3)]
    # s2 keeps its place (1 left) ahead of s3
    assert ob.submit("b2", "buy", 100, 2) == [T("b2", "s2", 100, 1), T("b2", "s3", 100, 1)]


def test_price_priority_and_partial_fill_rests():
    ob = OrderBook()
    ob.submit("s1", "sell", 102, 5)
    ob.submit("s2", "sell", 101, 5)
    ob.submit("s3", "sell", 103, 5)
    trades = ob.submit("b1", "buy", 102, 8)
    assert trades == [T("b1", "s2", 101, 5), T("b1", "s1", 102, 3)]
    assert ob.depth("sell") == [(102, 2), (103, 5)]
    assert ob.best_bid() is None
    ob.submit("b2", "buy", 99, 7)
    trades = ob.submit("s9", "sell", 99, 10)
    assert trades == [T("b2", "s9", 99, 7)]
    assert ob.depth("sell")[0] == (99, 3)
    assert ob.best_ask() == 99


def test_market_order_sweeps_and_never_rests():
    ob = OrderBook()
    ob.submit("s1", "sell", 100, 3)
    ob.submit("s2", "sell", 120, 3)
    trades = ob.submit("m1", "buy", None, 10)
    assert trades == [T("m1", "s1", 100, 3), T("m1", "s2", 120, 3)]
    assert ob.best_bid() is None and ob.depth("buy") == []
    assert ob.cancel("m1") is False
    assert ob.submit("m2", "sell", None, 5) == []
    assert ob.best_ask() is None


def test_cancel_removes_order_and_level():
    ob = OrderBook()
    ob.submit("b1", "buy", 100, 2)
    ob.submit("b2", "buy", 100, 3)
    ob.submit("b3", "buy", 99, 1)
    assert ob.cancel("b1") is True
    assert ob.depth("buy") == [(100, 3), (99, 1)]
    assert ob.cancel("b2") is True
    assert ob.best_bid() == 99
    assert ob.depth("buy") == [(99, 1)]
    assert ob.cancel("b2") is False
    assert ob.cancel("nope") is False
    assert ob.submit("s1", "sell", 99, 1) == [T("b3", "s1", 99, 1)]


def test_filled_order_cannot_be_cancelled_and_id_reusable():
    ob = OrderBook()
    ob.submit("s1", "sell", 100, 1)
    ob.submit("b1", "buy", 100, 1)
    assert ob.cancel("s1") is False
    assert ob.cancel("b1") is False
    assert ob.submit("s1", "sell", 100, 1) == []  # id free again


def test_validation():
    ob = OrderBook()
    ob.submit("a", "buy", 10, 1)
    with pytest.raises(ValueError):
        ob.submit("a", "sell", 20, 1)
    with pytest.raises(ValueError):
        ob.submit("x", "hold", 10, 1)
    with pytest.raises(ValueError):
        ob.submit("x", "buy", 10, 0)
    with pytest.raises(ValueError):
        ob.submit("x", "buy", 0, 1)
    with pytest.raises(ValueError):
        ob.submit("x", "buy", -5, 1)
    with pytest.raises(ValueError):
        ob.depth("bid")
    assert ob.depth("buy") == [(10, 1)]


def test_multi_level_depth_ordering():
    ob = OrderBook()
    for i, p in enumerate([100, 98, 101, 99]):
        ob.submit("b%d" % i, "buy", p, i + 1)
    for i, p in enumerate([110, 108, 109]):
        ob.submit("s%d" % i, "sell", p, 2)
    assert ob.depth("buy") == [(101, 3), (100, 1), (99, 4), (98, 2)]
    assert ob.depth("sell") == [(108, 2), (109, 2), (110, 2)]
    assert ob.best_bid() == 101 and ob.best_ask() == 108
