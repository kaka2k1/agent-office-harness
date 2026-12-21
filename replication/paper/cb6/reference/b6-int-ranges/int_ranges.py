import re

_TOKEN = re.compile(r"^(-?\d+)(?:-(-?\d+))?$")


def compress(nums, min_run=3):
    if min_run < 2:
        raise ValueError("min_run must be >= 2")
    vals = sorted(set(nums))
    parts = []
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[j] + 1:
            j += 1
        if j - i + 1 >= min_run:
            parts.append("%d-%d" % (vals[i], vals[j]))
        else:
            parts.extend(str(v) for v in vals[i:j + 1])
        i = j + 1
    return ",".join(parts)


def _intervals(text):
    if not text.strip():
        return []
    out = []
    for raw in text.split(","):
        tok = raw.strip()
        m = _TOKEN.match(tok)
        if not m:
            raise ValueError("bad token: %r" % (raw,))
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) is not None else lo
        if lo > hi:
            raise ValueError("descending range: %r" % (tok,))
        out.append((lo, hi))
    return out


def expand(text, limit=100000):
    ivs = _intervals(text)
    merged = []
    for lo, hi in sorted(ivs):
        if merged and lo <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    if sum(hi - lo + 1 for lo, hi in merged) > limit:
        raise ValueError("too many values")
    out = []
    for lo, hi in merged:
        out.extend(range(lo, hi + 1))
    return out


def contains(text, n):
    return any(lo <= n <= hi for lo, hi in _intervals(text))


def merge(a, b):
    return compress(expand(a) + expand(b))
