"""Monthly recurring revenue (MRR) bridge from subscription events."""


def prev_month(month):
    y, m = int(month[:4]), int(month[5:7])
    if m == 1:
        return "%04d-12" % (y - 1)
    return "%04d-%02d" % (y, m - 1)


def _normalize(events):
    """customer -> sorted [(month, mrr)]; the LAST event of a customer in a month wins."""
    per = {}
    for ev in events:
        if ev["mrr"] < 0:
            raise ValueError("mrr must be >= 0")
        per.setdefault(ev["customer"], {})[ev["month"]] = ev["mrr"]
    return {c: sorted(d.items()) for c, d in per.items()}


def _level(history, month):
    level = 0
    for m, v in history:
        if m > month:
            break
        level = v
    return level


def mrr_by_month(events, months):
    hist = _normalize(events)
    return {m: sum(_level(h, m) for h in hist.values()) for m in months}


def bridge(events, month):
    hist = _normalize(events)
    prev_m = prev_month(month)
    out = {"opening": 0, "new": 0, "reactivation": 0, "expansion": 0,
           "contraction": 0, "churn": 0, "closing": 0}
    for h in hist.values():
        before, after = _level(h, prev_m), _level(h, month)
        out["opening"] += before
        out["closing"] += after
        if before == 0 and after > 0:
            if any(m <= prev_m and v > 0 for m, v in h):
                out["reactivation"] += after
            else:
                out["new"] += after
        elif before > 0 and after == 0:
            out["churn"] += before
        elif after > before > 0:
            out["expansion"] += after - before
        elif 0 < after < before:
            out["contraction"] += before - after
    return out


def net_revenue_retention(events, month):
    b = bridge(events, month)
    if b["opening"] == 0:
        return None
    kept = b["opening"] + b["expansion"] - b["contraction"] - b["churn"]
    return round(kept * 100 / b["opening"], 2)


def growth_rates(events, months):
    totals = mrr_by_month(events, months)
    out = []
    for a, b in zip(months, months[1:]):
        out.append(None if totals[a] == 0 else round((totals[b] - totals[a]) * 100 / totals[a], 2))
    return out
