"""Price lists with quantity breaks. Money is integer cents."""


def _check_qty(qty):
    if not isinstance(qty, int) or qty <= 0:
        raise ValueError("qty must be a positive integer")


def _effective(list_price, sku, qty, breaks):
    best = None
    for min_qty, price in (breaks or {}).get(sku, []):
        if min_qty <= qty and (best is None or min_qty > best[0]):
            best = (min_qty, price)
    return list_price if best is None else best[1]


def unit_price(prices, sku, qty=1, breaks=None):
    """Unit price for `qty` units of sku (KeyError for an unknown sku)."""
    _check_qty(qty)
    return _effective(prices[sku], sku, qty, breaks)


def line_total(prices, sku, qty, breaks=None):
    _check_qty(qty)
    return qty * unit_price(prices, sku, qty, breaks)


def _totals_by_sku(prices, lines):
    sums = {}
    for sku, qty in lines:
        _check_qty(qty)
        prices[sku]
        sums[sku] = sums.get(sku, 0) + qty
    return sums


def order_total(prices, lines, breaks=None):
    """lines: list of (sku, qty)."""
    sums = _totals_by_sku(prices, lines)
    return sum(qty * _effective(prices[sku], sku, sums[sku], breaks) for sku, qty in lines)


def quote(prices, lines, breaks=None):
    sums = _totals_by_sku(prices, lines)
    out = []
    listed = 0
    for sku, qty in lines:
        price = _effective(prices[sku], sku, sums[sku], breaks)
        out.append({"sku": sku, "qty": qty, "unit_price": price, "total": qty * price})
        listed += qty * prices[sku]
    total = sum(l["total"] for l in out)
    return {"lines": out, "total": total, "saved": listed - total}


def next_break(breaks, sku, qty):
    """(units_needed, unit_price) for the next break above qty, or None."""
    higher = [b for b in (breaks or {}).get(sku, []) if b[0] > qty]
    if not higher:
        return None
    min_qty, price = min(higher, key=lambda b: b[0])
    return (min_qty - qty, price)


def price_table(prices):
    """[(sku, price)] sorted by sku."""
    return sorted(prices.items())


def format_cents(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)
