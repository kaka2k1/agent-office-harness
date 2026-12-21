"""ABC (Pareto) classification of SKUs by annual value."""


def _check(items, a_pct, b_pct):
    if not (0 < a_pct <= b_pct <= 100):
        raise ValueError("need 0 < a_pct <= b_pct <= 100")
    for sku, v in items.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
            raise ValueError("invalid value for %r" % (sku,))


def ranking(items):
    """SKUs sorted by value descending, ties by sku ascending: list of (sku, value)."""
    for sku, v in items.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
            raise ValueError("invalid value for %r" % (sku,))
    return sorted(items.items(), key=lambda kv: (-kv[1], kv[0]))


def classify(items, a_pct=80, b_pct=95):
    _check(items, a_pct, b_pct)
    total = sum(items.values())
    out = {}
    cum = 0
    for sku, v in ranking(items):
        if total == 0:
            out[sku] = "C"
        elif cum * 100 < a_pct * total:
            out[sku] = "A"
        elif cum * 100 < b_pct * total:
            out[sku] = "B"
        else:
            out[sku] = "C"
        cum += v
    return out


def summary(items, a_pct=80, b_pct=95):
    cls = classify(items, a_pct, b_pct)
    res = {c: {"count": 0, "value": 0} for c in "ABC"}
    for sku, c in cls.items():
        res[c]["count"] += 1
        res[c]["value"] += items[sku]
    return res


def abc_report(items, a_pct=80, b_pct=95):
    cls = classify(items, a_pct, b_pct)
    total = sum(items.values())
    rows = []
    cum = 0
    for sku, v in ranking(items):
        cum += v
        pct = round(cum / total * 100, 2) if total else 0.0
        rows.append((sku, v, cls[sku], pct))
    return rows
