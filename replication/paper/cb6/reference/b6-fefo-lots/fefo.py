from datetime import date, timedelta


class ShortageError(Exception):
    def __init__(self, missing):
        super().__init__("short by %d" % missing)
        self.missing = missing


def _ok(lot, cutoff, sku):
    if lot["qty"] <= 0:
        return False
    if sku is not None and lot["sku"] != sku:
        return False
    if lot["expiry"] is None:
        return True
    return date.fromisoformat(lot["expiry"]) >= cutoff


def _order(lot):
    e = lot["expiry"]
    return (e is None, e or "", lot["lot"])


def allocate(lots, qty, today, min_shelf_days=0, allow_partial=False, sku=None):
    if qty <= 0:
        raise ValueError("qty must be positive")
    cutoff = today + timedelta(days=min_shelf_days)
    pool = sorted((l for l in lots if _ok(l, cutoff, sku)), key=_order)
    picks = []
    need = qty
    for l in pool:
        if need == 0:
            break
        take = min(l["qty"], need)
        picks.append((l["lot"], take))
        need -= take
    if need and not allow_partial:
        raise ShortageError(need)
    return picks


def apply_picks(lots, picks):
    taken = {}
    for lot, n in picks:
        taken[lot] = taken.get(lot, 0) + n
    out = []
    for l in lots:
        t = taken.get(l["lot"], 0)
        if t > l["qty"]:
            raise ValueError("over-pick on %s" % l["lot"])
        rest = l["qty"] - t
        if t and rest == 0:
            continue
        out.append(dict(l, qty=rest))
    return out


def expired_report(lots, today):
    rows = []
    for l in lots:
        if l["qty"] > 0 and l["expiry"] is not None:
            exp = date.fromisoformat(l["expiry"])
            if exp < today:
                rows.append((l["expiry"], l["lot"], {"lot": l["lot"], "sku": l["sku"], "qty": l["qty"],
                                                    "days_over": (today - exp).days}))
    rows.sort(key=lambda x: (x[0], x[1]))
    return [r[2] for r in rows]
