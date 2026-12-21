"""Portfolio rebalancing into whole shares (prices in integer cents)."""
from fractions import Fraction


def portfolio_value(holdings, prices):
    total = 0
    for ticker, shares in holdings.items():
        if shares:
            total += shares * prices[ticker]
    return total


def _check_targets(targets):
    total = sum(Fraction(str(w)) for w in targets.values())
    if total != 100 or any(Fraction(str(w)) < 0 for w in targets.values()):
        raise ValueError("target weights must be >= 0 and sum to exactly 100")


def target_shares(holdings, prices, targets, cash=0):
    """Whole shares wanted per ticker (rounded DOWN); tickers held but not targeted want 0."""
    _check_targets(targets)
    for t in targets:
        if t not in prices or prices[t] <= 0:
            raise ValueError("missing or bad price for %r" % t)
    total = portfolio_value(holdings, prices) + cash
    out = {}
    for t in set(targets) | set(holdings):
        w = Fraction(str(targets.get(t, 0)))
        if w == 0:
            out[t] = 0
        else:
            value = total * w / 100
            out[t] = int(value // prices[t])
    return out


def rebalance_trades(holdings, prices, targets, cash=0, min_trade_value=0):
    """ticker -> share delta (buy > 0, sell < 0); zero deltas and trades worth less than min_trade_value are omitted."""
    want = target_shares(holdings, prices, targets, cash)
    trades = {}
    for t, n in want.items():
        delta = n - holdings.get(t, 0)
        if delta == 0:
            continue
        if abs(delta) * prices[t] < min_trade_value:
            continue
        trades[t] = delta
    return trades


def cash_after(holdings, prices, trades, cash=0):
    spent = sum(d * prices[t] for t, d in trades.items())
    return cash - spent


def drift_pct(holdings, prices, targets):
    """ticker -> current weight minus target weight, in percentage points, rounded to 2 decimals (float)."""
    total = portfolio_value(holdings, prices)
    out = {}
    for t in set(targets) | set(holdings):
        cur = Fraction(holdings.get(t, 0) * prices.get(t, 0) * 100, total) if total else Fraction(0)
        out[t] = round(float(cur - Fraction(str(targets.get(t, 0)))), 2)
    return out
