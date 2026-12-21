"""Progressive (marginal) tax bands.

bands = [(upper, rate_pct), ...]: income up to `upper` (exclusive cumulative
threshold) is taxed at rate_pct; the last band has upper=None (no limit).
Income and tax are integer currency units.
"""
import math
from fractions import Fraction


def _half_up(x):
    return int(math.floor(Fraction(x) + Fraction(1, 2)))


def validate_bands(bands):
    if not bands:
        raise ValueError("no bands")
    prev = 0
    for i, (upper, rate) in enumerate(bands):
        if not 0 <= rate < 100:
            raise ValueError("rate out of range")
        last = i == len(bands) - 1
        if last:
            if upper is not None:
                raise ValueError("last band must be open-ended")
        else:
            if upper is None or upper <= prev:
                raise ValueError("band limits must be strictly increasing")
            prev = upper


def _portions(income, bands):
    """Yield (lower, upper, taxable_amount, rate) for every band touched."""
    lower = 0
    for upper, rate in bands:
        top = income if upper is None else min(income, upper)
        taxable = max(0, top - lower)
        yield lower, upper, taxable, rate
        if upper is None:
            break
        lower = upper


def tax_for(income, bands):
    """Total tax: exact sum over bands, rounded half up ONCE at the end."""
    validate_bands(bands)
    if income < 0:
        raise ValueError("negative income")
    exact = sum(Fraction(t * r, 100) for _lo, _up, t, r in _portions(income, bands))
    return _half_up(exact)


def band_breakdown(income, bands):
    """Rows for bands with taxable > 0; each row's tax is rounded half up on its own."""
    validate_bands(bands)
    if income < 0:
        raise ValueError("negative income")
    rows = []
    for lo, up, t, r in _portions(income, bands):
        if t > 0:
            rows.append({"from": lo, "to": up, "taxable": t, "rate": r,
                         "tax": _half_up(Fraction(t * r, 100))})
    return rows


def marginal_rate(income, bands):
    """Rate that applies to the NEXT unit earned on top of `income`."""
    validate_bands(bands)
    if income < 0:
        raise ValueError("negative income")
    for upper, rate in bands:
        if upper is None or income < upper:
            return rate


def effective_rate(income, bands):
    """tax / income * 100 rounded half up to 2 decimals (0.0 when income is 0)."""
    if income == 0:
        validate_bands(bands)
        return 0.0
    return _half_up(Fraction(tax_for(income, bands) * 10000, income)) / 100.0


def gross_from_net(net, bands):
    """Smallest gross income whose net (gross - tax) is >= net."""
    validate_bands(bands)
    if net < 0:
        raise ValueError("negative net")
    lo, hi = 0, max(net, 1)
    while hi - tax_for(hi, bands) < net:
        hi *= 2
    while lo < hi:
        mid = (lo + hi) // 2
        if mid - tax_for(mid, bands) >= net:
            hi = mid
        else:
            lo = mid + 1
    return lo
