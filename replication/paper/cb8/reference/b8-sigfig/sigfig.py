import re
from decimal import Decimal, ROUND_HALF_UP


def _check_n(n):
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be an int >= 1")


def _rounded(x, n):
    d = Decimal(str(x))
    if d == 0:
        return d
    exp = d.adjusted()
    q = Decimal(1).scaleb(exp - n + 1)
    return d.quantize(q, rounding=ROUND_HALF_UP)


def round_sig(x, n):
    _check_n(n)
    r = _rounded(x, n)
    if r == 0:
        return 0.0
    return float(r)


def format_sig(x, n):
    _check_n(n)
    r = _rounded(x, n)
    if r == 0:
        return "0" if n == 1 else "0." + "0" * (n - 1)
    sign = "-" if r < 0 else ""
    exp = r.adjusted()
    ds = "".join(str(c) for c in r.as_tuple().digits)[:n]
    ds = ds.ljust(n, "0")
    if exp >= n:
        mant = ds[0] + ("." + ds[1:] if n > 1 else "")
        return "%s%se%+d" % (sign, mant, exp)
    if exp >= 0:
        head = ds[:exp + 1]
        tail = ds[exp + 1:]
        return sign + head + ("." + tail if tail else "")
    return sign + "0." + "0" * (-exp - 1) + ds


def count_sig(s):
    if not isinstance(s, str):
        raise ValueError("not a string")
    m = re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", s.strip())
    if not m:
        raise ValueError("not a number: %r" % s)
    mant = m.group(1)
    has_point = "." in mant
    digits = mant.replace(".", "")
    if not digits.strip("0"):
        return max(1, len(mant.split(".")[1]) if has_point else 1)
    digits = digits.lstrip("0")
    if not has_point:
        digits = digits.rstrip("0")
    return len(digits)


def product_sig(a, b):
    n = min(count_sig(a), count_sig(b))
    return format_sig(Decimal(a) * Decimal(b), n)
