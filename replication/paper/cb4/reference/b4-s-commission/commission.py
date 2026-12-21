"""Tinh hoa hong theo bac (so tien la xu, ty le la basis point)."""


def validate_tiers(tiers):
    if not tiers:
        raise ValueError("no tiers")
    prev = None
    for threshold, bps in tiers:
        if bps < 0:
            raise ValueError("negative rate")
        if prev is None:
            if threshold != 0:
                raise ValueError("first threshold must be 0")
        elif threshold <= prev:
            raise ValueError("thresholds must be strictly ascending")
        prev = threshold


def _half_up(num, den):
    return (2 * num + den) // (2 * den)


def commission(amount, tiers, mode="marginal"):
    validate_tiers(tiers)
    if mode not in ("marginal", "retro"):
        raise ValueError("unknown mode %r" % (mode,))
    if amount <= 0:
        return 0
    if mode == "retro":
        rate = 0
        for threshold, bps in tiers:
            if threshold <= amount:
                rate = bps
        return _half_up(amount * rate, 10000)
    total = 0
    for i, (threshold, bps) in enumerate(tiers):
        upper = tiers[i + 1][0] if i + 1 < len(tiers) else None
        if amount <= threshold:
            break
        top = amount if upper is None else min(amount, upper)
        total += (top - threshold) * bps
    return _half_up(total, 10000)


def rep_commissions(sales, tiers, mode="marginal"):
    validate_tiers(tiers)
    net = {}
    for rep, amount in sales:
        net[rep] = net.get(rep, 0) + amount
    return {rep: commission(net[rep], tiers, mode) for rep in sorted(net)}


def next_tier_gap(amount, tiers):
    validate_tiers(tiers)
    for threshold, _ in tiers:
        if threshold > amount:
            return threshold - amount
    return None
