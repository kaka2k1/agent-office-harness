"""Retail markdown ladder: clearance prices by weeks on shelf (integer cents)."""


def _half_up(num, den):
    return (2 * num + den) // (2 * den)


def _ceil(num, den):
    return -(-num // den)


def discount_pct_for(ladder, weeks):
    if weeks < 0:
        raise ValueError("weeks must be >= 0")
    best_start, pct = -1, 0
    for start, p in ladder:
        if not 0 <= p <= 100:
            raise ValueError("discount out of range")
        if start <= weeks and start > best_start:
            best_start, pct = start, p
    return pct


def charm(price):
    """Largest price <= price that ends in 99 cents; small prices stay as they are."""
    if price < 99:
        return price
    return (price + 1) // 100 * 100 - 1


def floor_price(cost_cents, floor_margin_pct):
    return _ceil(cost_cents * (100 + floor_margin_pct), 100)


def price_for(list_cents, cost_cents, weeks, ladder, floor_margin_pct=10):
    if list_cents <= 0 or cost_cents < 0 or floor_margin_pct < 0:
        raise ValueError("bad price inputs")
    disc = discount_pct_for(ladder, weeks)
    if disc == 0:
        return list_cents
    price = _half_up(list_cents * (100 - disc), 100)
    price = charm(price)
    price = max(price, floor_price(cost_cents, floor_margin_pct))
    return min(price, list_cents)


def schedule(list_cents, cost_cents, ladder, floor_margin_pct=10):
    last = max((s for s, _ in ladder), default=0)
    out = []
    for week in range(last + 1):
        price = price_for(list_cents, cost_cents, week, ladder, floor_margin_pct)
        if not out or out[-1][1] != price:
            out.append((week, price))
    return out


def margin_pct(price, cost):
    if price <= 0:
        raise ValueError("price must be positive")
    return round((price - cost) * 100 / price, 2)
