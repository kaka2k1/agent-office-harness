"""Ski-pass pricing. Money is an integer number of cents."""

BASE = {"adult": 6000, "senior": 5000, "youth": 4500, "child": 3000, "free": 0}   # cents per day
DAY_PCT = [100, 90, 80, 70]    # price of day 1, 2, 3, 4...; later days keep the last percentage
PEAK_PCT = 125                 # a peak day costs 125% of its (already discounted) day price
GROUP_MIN = 10                 # this many PAYING persons earn the group discount
GROUP_DISCOUNT_PCT = 10


def half_up_div(n, d):
    """n / d rounded to the nearest integer, exact halves up (n >= 0, d > 0)."""
    return (2 * n + d) // (2 * d)


def age_group(age):
    """free (< 6), child (6-12), youth (13-17), adult (18-64), senior (65+)."""
    if age < 0:
        raise ValueError("negative age")
    if age < 6:
        return "free"
    if age <= 12:
        return "child"
    if age <= 17:
        return "youth"
    if age <= 64:
        return "adult"
    return "senior"


def day_pct(day):
    """Percentage of the base price charged for the given day (1-based)."""
    if day < 1:
        raise ValueError("day must be >= 1")
    return DAY_PCT[min(day, len(DAY_PCT)) - 1]


def _units(days, peak):
    """sum over days of day percentage * 100 (or * PEAK_PCT on peak days)."""
    if days < 1:
        raise ValueError("days must be >= 1")
    peak_days = {d for d in peak if 1 <= d <= days}
    return sum(day_pct(d) * (PEAK_PCT if d in peak_days else 100) for d in range(1, days + 1))


def pass_price(age, days, peak=()):
    """Price of a `days`-day pass, rounded half up ONCE at the end."""
    group = age_group(age)
    return half_up_div(BASE[group] * _units(days, peak), 10000)


def group_quote(ages, days, peak=()):
    """{"prices": [...], "subtotal", "group_discount", "total"}."""
    prices = [pass_price(a, days, peak) for a in ages]
    subtotal = sum(prices)
    paying = sum(1 for p in prices if p > 0)
    discount = half_up_div(subtotal * GROUP_DISCOUNT_PCT, 100) if paying >= GROUP_MIN else 0
    return {"prices": prices, "subtotal": subtotal, "group_discount": discount,
            "total": subtotal - discount}


def price_table(days, peak=()):
    """{group: price} for adult, senior, youth, child (in that order)."""
    units = _units(days, peak)
    return {g: half_up_div(BASE[g] * units, 10000) for g in BASE if g != "free"}
