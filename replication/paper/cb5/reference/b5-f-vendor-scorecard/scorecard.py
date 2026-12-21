"""Supplier scorecard from purchase-order history (dates are ISO strings YYYY-MM-DD)."""
from datetime import date, timedelta

DEFAULT_WEIGHTS = {"on_time": 5, "fill": 3, "quality": 2}


def on_time(order, grace_days=0):
    """Delivered (delivered is not None) on or before the promised date + grace_days."""
    if grace_days < 0:
        raise ValueError("negative grace_days")
    if order.get("delivered") is None:
        return False
    limit = date.fromisoformat(order["promised"]) + timedelta(days=grace_days)
    return date.fromisoformat(order["delivered"]) <= limit


def vendor_stats(orders, grace_days=0, since=None):
    """vendor -> {"orders", "on_time_pct", "fill_pct", "defect_pct"} (vendors in order of first appearance).

    on_time_pct = share of orders that are on time; fill_pct = sum(min(received, ordered)) / sum(ordered);
    defect_pct = sum(defects) / sum(received) (0.0 when nothing was received). All percentages are
    rounded to 1 decimal (Python round)."""
    groups = {}
    for o in orders:
        if since is not None and o["promised"] < since:
            continue
        groups.setdefault(o["vendor"], []).append(o)
    out = {}
    for vendor, rows in groups.items():
        ordered = sum(r["qty_ordered"] for r in rows)
        received = sum(r["qty_received"] for r in rows)
        filled = sum(min(r["qty_received"], r["qty_ordered"]) for r in rows)
        out[vendor] = {
            "orders": len(rows),
            "on_time_pct": round(100 * sum(on_time(r, grace_days) for r in rows) / len(rows), 1),
            "fill_pct": round(100 * filled / ordered, 1) if ordered else 0.0,
            "defect_pct": round(100 * sum(r["defects"] for r in rows) / received, 1) if received else 0.0,
        }
    return out


def score(stats, weights=None):
    """Weighted score 0..100 (1 decimal): on_time_pct, fill_pct and quality = 100 - defect_pct with the
    given weights (default DEFAULT_WEIGHTS), divided by the sum of the weights."""
    if weights is None:
        w = DEFAULT_WEIGHTS
    else:
        if set(weights) - set(DEFAULT_WEIGHTS) or any(v < 0 for v in weights.values()):
            raise ValueError("invalid weights")
        w = {k: weights.get(k, 0) for k in DEFAULT_WEIGHTS}
        if sum(w.values()) == 0:
            raise ValueError("weights sum to zero")
    parts = (w["on_time"] * stats["on_time_pct"], w["fill"] * stats["fill_pct"],
             w["quality"] * (100 - stats["defect_pct"]))
    return round(sum(parts) / sum(w.values()), 1)


def grade(value):
    if value >= 90:
        return "A"
    if value >= 75:
        return "B"
    if value >= 60:
        return "C"
    return "D"


def ranking(orders, grace_days=0, since=None, weights=None, min_orders=1):
    """[(vendor, score)] best first, ties by vendor name; vendors with fewer than min_orders orders are left out."""
    if min_orders < 1:
        raise ValueError("min_orders must be >= 1")
    rows = [(v, score(s, weights)) for v, s in vendor_stats(orders, grace_days, since).items()
            if s["orders"] >= min_orders]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


def report(orders, grace_days=0, since=None, weights=None, min_orders=1):
    stats = vendor_stats(orders, grace_days, since)
    return [{"vendor": v, "orders": stats[v]["orders"], "score": sc, "grade": grade(sc)}
            for v, sc in ranking(orders, grace_days, since, weights, min_orders)]
