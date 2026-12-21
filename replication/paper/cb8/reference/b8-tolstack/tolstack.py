import math


def _clean(parts):
    if not parts:
        raise ValueError("empty stack")
    out = []
    for p in parts:
        if "name" not in p or "nominal" not in p:
            raise ValueError("part needs name and nominal")
        plus = p.get("plus", 0.0)
        minus = p.get("minus", plus)
        d = p.get("dir", 1)
        if plus < 0 or minus < 0:
            raise ValueError("negative tolerance")
        if d not in (1, -1):
            raise ValueError("dir must be +1 or -1")
        out.append((p["name"], float(p["nominal"]), float(plus), float(minus), d))
    return out


def gap_nominal(parts):
    return round(sum(d * n for _, n, _, _, d in _clean(parts)), 6)


def worst_case(parts):
    lo = hi = 0.0
    for _, n, plus, minus, d in _clean(parts):
        if d == 1:
            lo += n - minus
            hi += n + plus
        else:
            lo += -(n + plus)
            hi += -(n - minus)
    return round(lo, 6), round(hi, 6)


def _equiv(parts):
    res = []
    for name, n, plus, minus, d in _clean(parts):
        mean = d * (n + (plus - minus) / 2.0)
        half = (plus + minus) / 2.0
        res.append((name, mean, half))
    return res


def rss(parts):
    eq = _equiv(parts)
    mean = sum(m for _, m, _ in eq)
    t = math.sqrt(sum(h * h for _, _, h in eq))
    return round(mean - t, 6), round(mean + t, 6)


def check_fit(parts, min_gap, max_gap=None, method="worst"):
    if method == "worst":
        lo, hi = worst_case(parts)
    elif method == "rss":
        lo, hi = rss(parts)
    else:
        raise ValueError("unknown method")
    margin_min = round(lo - min_gap, 6)
    margin_max = None if max_gap is None else round(max_gap - hi, 6)
    ok = margin_min >= 0 and (margin_max is None or margin_max >= 0)
    return {"lo": lo, "hi": hi, "margin_min": margin_min, "margin_max": margin_max, "ok": ok}


def contributions(parts):
    eq = _equiv(parts)
    total = sum(h * h for _, _, h in eq)
    rows = []
    for name, _, h in eq:
        pct = round(h * h / total * 100.0, 2) if total > 0 else 0.0
        rows.append((name, pct))
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows
