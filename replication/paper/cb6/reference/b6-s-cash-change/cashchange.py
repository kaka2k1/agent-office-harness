"""Making change from a cash drawer with limited stock."""

INF = float("inf")


def _check_stock(stock):
    for d, n in stock.items():
        if isinstance(d, bool) or not isinstance(d, int) or d <= 0:
            raise ValueError("bad denomination %r" % (d,))
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError("bad count for %r" % (d,))


def make_change(amount, stock):
    if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
        raise ValueError("amount must be an int >= 0")
    _check_stock(stock)
    denoms = sorted((d for d, n in stock.items() if n > 0), reverse=True)
    n = len(denoms)
    # g[i][a] = min pieces to make a using denoms[i:]
    g = [[INF] * (amount + 1) for _ in range(n + 1)]
    g[n][0] = 0
    for i in range(n - 1, -1, -1):
        d, cnt = denoms[i], stock[denoms[i]]
        for a in range(amount + 1):
            best = INF
            for k in range(0, min(cnt, a // d) + 1):
                v = g[i + 1][a - k * d] + k
                if v < best:
                    best = v
            g[i][a] = best
    if g[0][amount] == INF:
        return None
    res = {}
    a = amount
    for i, d in enumerate(denoms):
        for k in range(min(stock[d], a // d), -1, -1):
            if g[i + 1][a - k * d] + k == g[i][a]:
                if k:
                    res[d] = k
                a -= k * d
                break
    return res


def total(pieces):
    return sum(d * n for d, n in pieces.items())


def sell(price, tendered, stock):
    if isinstance(price, bool) or not isinstance(price, int) or price < 0:
        raise ValueError("price must be an int >= 0")
    _check_stock(stock)
    _check_stock(tendered)
    paid = total(tendered)
    if paid < price:
        raise ValueError("tendered amount is less than the price")
    change = make_change(paid - price, stock)
    if change is None:
        return None
    new_stock = dict(stock)
    for d, n in change.items():
        new_stock[d] -= n
    for d, n in tendered.items():
        new_stock[d] = new_stock.get(d, 0) + n
    return change, new_stock
