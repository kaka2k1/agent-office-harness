"""Day-count interest on cash balances (all money in integer cents)."""
from datetime import date
from fractions import Fraction

BASES = ("ACT/360", "ACT/365", "30/360")


def days_between(d1, d2):
    if d2 < d1:
        raise ValueError("end before start")
    return (d2 - d1).days


def _fraction(d1, d2, basis):
    if basis not in BASES:
        raise ValueError("unknown basis %r" % (basis,))
    if d2 < d1:
        raise ValueError("end before start")
    if basis == "ACT/360":
        return Fraction((d2 - d1).days, 360)
    if basis == "ACT/365":
        return Fraction((d2 - d1).days, 365)
    a = min(d1.day, 30)
    b = min(d2.day, 30)
    return Fraction(360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (b - a), 360)


def year_fraction(d1, d2, basis="ACT/365"):
    return float(_fraction(d1, d2, basis))


def _half_up(x):
    """Round a Fraction (>= 0) to the nearest int, halves up."""
    return int((x + Fraction(1, 2)) // 1)


def _rate(rate_pct):
    return Fraction(str(rate_pct)) / 100


def accrued_interest(principal, rate_pct, d1, d2, basis="ACT/365"):
    if principal < 0 or rate_pct < 0:
        raise ValueError("negative principal or rate")
    return _half_up(Fraction(principal) * _rate(rate_pct) * _fraction(d1, d2, basis))


def balance_timeline(events, end):
    """events: list of (date, delta_cents). Returns [(start, stop, balance)]."""
    by_day = {}
    for d, delta in events:
        if d >= end:
            continue
        by_day[d] = by_day.get(d, 0) + delta
    days = sorted(by_day)
    out = []
    bal = 0
    for i, d in enumerate(days):
        bal += by_day[d]
        stop = days[i + 1] if i + 1 < len(days) else end
        out.append((d, stop, bal))
    return out


def interest_on_balances(events, rate_pct, end, basis="ACT/365"):
    total = Fraction(0)
    for start, stop, bal in balance_timeline(events, end):
        if bal <= 0:
            continue
        total += Fraction(bal) * _rate(rate_pct) * _fraction(start, stop, basis)
    return _half_up(total)
