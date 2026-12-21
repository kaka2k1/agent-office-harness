"""Capital-budgeting helpers: NPV, IRR, payback and profitability index."""


def _check_rate(rate):
    if rate <= -1:
        raise ValueError("rate must be > -1")


def _f(rate, flows):
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(flows))


def npv(rate, flows):
    _check_rate(rate)
    return round(_f(rate, flows), 2)


def irr(flows, lo=-0.99, hi=10.0):
    if not (min(flows, default=0) < 0 < max(flows, default=0)):
        return None
    f_lo, f_hi = _f(lo, flows), _f(hi, flows)
    if f_lo * f_hi > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        f_mid = _f(mid, flows)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return round((lo + hi) / 2, 6)


def _payback(values):
    if not values:
        return None
    if values[0] >= 0:
        return 0.0
    cum = values[0]
    for t in range(1, len(values)):
        prev = cum
        cum += values[t]
        if cum >= 0:
            return round(t - 1 + (-prev) / values[t], 4)
    return None


def payback_period(flows):
    return _payback(list(flows))


def discounted_payback(rate, flows):
    _check_rate(rate)
    return _payback([cf / (1 + rate) ** t for t, cf in enumerate(flows)])


def profitability_index(rate, flows):
    _check_rate(rate)
    if not flows or flows[0] >= 0:
        raise ValueError("first flow must be an outflow")
    pv = sum(cf / (1 + rate) ** t for t, cf in enumerate(flows) if t > 0)
    return round(pv / -flows[0], 4)
