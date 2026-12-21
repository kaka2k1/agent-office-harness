import re
from decimal import Decimal, ROUND_HALF_UP

BIN_UNITS = ["B", "KiB", "MiB", "GiB", "TiB", "PiB"]
SI_UNITS = ["B", "kB", "MB", "GB", "TB", "PB"]

_FACTORS = {"": 1, "b": 1}
for _i, _p in enumerate("kmgtp", start=1):
    _FACTORS[_p + "b"] = 1000 ** _i
    _FACTORS[_p + "ib"] = 1024 ** _i
    _FACTORS[_p] = 1024 ** _i

_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*([A-Za-z]*)$")


def _quant(d, digits):
    return d.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)


def format_size(n, binary=True, digits=1):
    if digits < 0:
        raise ValueError("digits must be >= 0")
    base = 1024 if binary else 1000
    units = BIN_UNITS if binary else SI_UNITS
    sign = "-" if n < 0 else ""
    n = abs(n)
    if n < base:
        return "%s%d B" % (sign, n)
    idx = 0
    value = Decimal(n)
    while value >= base and idx < len(units) - 1:
        value /= base
        idx += 1
    q = _quant(value, digits)
    if q >= base and idx < len(units) - 1:
        idx += 1
        q = _quant(value / base, digits)
    return "%s%s %s" % (sign, q, units[idx])


def parse_size(text):
    m = _RE.match(text.strip())
    if not m:
        raise ValueError("bad size: %r" % (text,))
    unit = m.group(2).lower()
    if unit not in _FACTORS:
        raise ValueError("unknown unit: %r" % (m.group(2),))
    total = Decimal(m.group(1)) * _FACTORS[unit]
    return int(total.quantize(Decimal(1), rounding=ROUND_HALF_UP))
