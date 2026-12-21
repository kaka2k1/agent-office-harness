"""Fuel log analysis using the full-tank method.

An entry is {"odo": int km, "liters": float, "full": bool, "cost": int cents}.
"""


def _half_up2(x):
    """Round a non-negative float to 2 decimals, .5 goes up."""
    return int(x * 100 + 0.5 + 1e-9) / 100.0


def _clean(entries):
    rows = sorted(entries, key=lambda e: e["odo"])
    for e in rows:
        if e["liters"] <= 0:
            raise ValueError("liters must be > 0")
        if e["odo"] < 0:
            raise ValueError("odo must be >= 0")
    return rows


def segments(entries):
    """Segments between consecutive FULL fill-ups.

    The fuel of the starting full fill-up belongs to the previous trip, so a
    segment counts only the entries AFTER the starting full fill-up up to and
    including the closing full fill-up. Entries before the first full fill-up
    are ignored.
    """
    rows = _clean(entries)
    result = []
    start = None
    liters = 0.0
    cost = 0
    for e in rows:
        if start is None:
            if e["full"]:
                start = e
            continue
        liters += e["liters"]
        cost += e.get("cost", 0)
        if e["full"]:
            km = e["odo"] - start["odo"]
            if km <= 0:
                raise ValueError("odometer did not advance between full fill-ups")
            result.append({"from_odo": start["odo"], "to_odo": e["odo"], "km": km,
                           "liters": round(liters, 3), "cost": cost,
                           "l_per_100km": _half_up2(liters / km * 100)})
            start = e
            liters = 0.0
            cost = 0
    return result


def average_consumption(entries):
    """Total liters / total km * 100 over all segments (None if no segment)."""
    segs = segments(entries)
    if not segs:
        return None
    return _half_up2(sum(s["liters"] for s in segs) / sum(s["km"] for s in segs) * 100)


def cost_per_km(entries):
    """Cents per km over all segments, 2 decimals (None if no segment)."""
    segs = segments(entries)
    if not segs:
        return None
    return _half_up2(sum(s["cost"] for s in segs) / sum(s["km"] for s in segs))


def worst_segment(entries):
    """Segment with the highest l_per_100km, earliest one on ties (None if none)."""
    segs = segments(entries)
    best = None
    for s in segs:
        if best is None or s["l_per_100km"] > best["l_per_100km"]:
            best = s
    return best


def range_estimate(entries, tank_liters):
    """Estimated km on a full tank at the average consumption (int, floor)."""
    avg = average_consumption(entries)
    if avg is None:
        return None
    if tank_liters <= 0:
        raise ValueError("tank must be > 0")
    return int(tank_liters / avg * 100)
