import pytest

from rebalance import (cash_after, drift_pct, portfolio_value, rebalance_trades,
                       target_shares)

PRICES = {"AAA": 1000, "BBB": 2500, "CCC": 300}


def test_portfolio_value():
    assert portfolio_value({"AAA": 10, "BBB": 4}, PRICES) == 20000
    assert portfolio_value({}, PRICES) == 0
    assert portfolio_value({"AAA": 0}, {}) == 0


def test_target_shares_floor():
    # total = 10*1000 + 4*2500 = 20000 ; AAA 50% -> 10000/1000 = 10 ; BBB 50% -> 10000/2500 = 4
    assert target_shares({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 50, "BBB": 50}) == {"AAA": 10, "BBB": 4}
    # CCC 60% of 20000 = 12000 / 300 = 40 ; AAA 40% = 8000 / 1000 = 8
    assert target_shares({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 40, "CCC": 60}) == {"AAA": 8, "BBB": 0, "CCC": 40}


def test_shares_are_floored_not_rounded():
    # total 20000; BBB 99% = 19800 / 2500 = 7.92 -> 7 ; AAA 1% = 200 / 1000 = 0.2 -> 0
    want = target_shares({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 1, "BBB": 99})
    assert want == {"AAA": 0, "BBB": 7}
    # CCC 70% of 20000 = 14000/300 = 46.67 -> 46 ; AAA 30% = 6000/1000 = 6
    assert target_shares({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 30, "CCC": 70})["CCC"] == 46


def test_cash_counts_toward_total():
    want = target_shares({"AAA": 10}, PRICES, {"AAA": 100}, cash=5600)
    assert want == {"AAA": 15}


def test_holdings_not_in_targets_are_sold_entirely():
    trades = rebalance_trades({"AAA": 10, "CCC": 20}, PRICES, {"AAA": 100})
    assert trades == {"AAA": 6, "CCC": -20}


def test_trades_basic_and_zero_omitted():
    trades = rebalance_trades({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 40, "CCC": 60})
    assert trades == {"AAA": -2, "BBB": -4, "CCC": 40}
    assert rebalance_trades({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 50, "BBB": 50}) == {}


def test_min_trade_value_threshold():
    h = {"AAA": 10, "BBB": 4}
    t = {"AAA": 40, "CCC": 60}
    # trade values: AAA 2*1000 = 2000, BBB 4*2500 = 10000, CCC 40*300 = 12000
    assert rebalance_trades(h, PRICES, t, min_trade_value=2000) == {"AAA": -2, "BBB": -4, "CCC": 40}
    assert rebalance_trades(h, PRICES, t, min_trade_value=2001) == {"BBB": -4, "CCC": 40}
    assert rebalance_trades(h, PRICES, t, min_trade_value=12001) == {}


def test_fractional_weights_exact():
    prices = {"X": 100, "Y": 100}
    # total 10000; X 33.3% = 3330 -> 33 shares ; Y 66.7% = 6670 -> 66 shares (floor of 66.7)
    assert target_shares({"X": 100}, prices, {"X": 33.3, "Y": 66.7}) == {"X": 33, "Y": 66}


def test_invalid_inputs():
    with pytest.raises(ValueError):
        rebalance_trades({"AAA": 1}, PRICES, {"AAA": 60, "BBB": 30})
    with pytest.raises(ValueError):
        rebalance_trades({"AAA": 1}, PRICES, {"AAA": 110, "BBB": -10})
    with pytest.raises(ValueError):
        rebalance_trades({"AAA": 1}, PRICES, {"AAA": 50, "ZZZ": 50})
    with pytest.raises(ValueError):
        target_shares({"AAA": 1}, {"AAA": 0}, {"AAA": 100})


def test_cash_after():
    trades = {"AAA": -2, "BBB": -4, "CCC": 40}
    assert cash_after({"AAA": 10, "BBB": 4}, PRICES, trades) == 2000 + 10000 - 12000
    assert cash_after({"AAA": 10}, PRICES, {"AAA": 3}, cash=5000) == 2000
    h = {"AAA": 10, "BBB": 4}
    t = rebalance_trades(h, PRICES, {"AAA": 1, "BBB": 99})
    assert cash_after(h, PRICES, t) == 2500


def test_drift_pct():
    d = drift_pct({"AAA": 10, "BBB": 4}, PRICES, {"AAA": 40, "BBB": 40, "CCC": 20})
    assert d == {"AAA": 10.0, "BBB": 10.0, "CCC": -20.0}
    d2 = drift_pct({"AAA": 1, "CCC": 1}, PRICES, {"AAA": 50, "CCC": 50})
    assert d2 == {"AAA": 26.92, "CCC": -26.92}
    assert drift_pct({}, PRICES, {"AAA": 100}) == {"AAA": -100.0}
