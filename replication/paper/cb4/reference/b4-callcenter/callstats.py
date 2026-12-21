"""Call-centre queue statistics.

A call is {"t": arrival second of day (0..86399), "wait": seconds in queue,
"outcome": "answered" | "abandoned"}.
"""
import math
from fractions import Fraction

SHORT_ABANDON = 5     # abandoned within this many seconds (inclusive) is ignored


def _half_up1(frac):
    return math.floor(Fraction(frac) * 10 + Fraction(1, 2)) / 10.0


def _validate(calls):
    for c in calls:
        if c["outcome"] not in ("answered", "abandoned"):
            raise ValueError("bad outcome")
        if c["wait"] < 0 or not 0 <= c["t"] < 86400:
            raise ValueError("bad call record")


def _counted(calls):
    """Calls that count towards the rates: everything except short abandons."""
    _validate(calls)
    return [c for c in calls
            if not (c["outcome"] == "abandoned" and c["wait"] <= SHORT_ABANDON)]


def service_level(calls, threshold=20):
    """% of counted calls answered with wait <= threshold (1 decimal), None if no counted calls."""
    counted = _counted(calls)
    if not counted:
        return None
    ok = sum(1 for c in counted if c["outcome"] == "answered" and c["wait"] <= threshold)
    return _half_up1(Fraction(ok * 100, len(counted)))


def abandon_rate(calls):
    """% of counted calls that were abandoned (1 decimal), None if no counted calls."""
    counted = _counted(calls)
    if not counted:
        return None
    bad = sum(1 for c in counted if c["outcome"] == "abandoned")
    return _half_up1(Fraction(bad * 100, len(counted)))


def avg_wait(calls):
    """Mean wait in seconds of ANSWERED calls only (1 decimal), None if none answered."""
    _validate(calls)
    waits = [c["wait"] for c in calls if c["outcome"] == "answered"]
    if not waits:
        return None
    return _half_up1(Fraction(sum(waits), len(waits)))


def hourly_load(calls):
    """{hour: {"offered", "answered", "abandoned"}} for hours that have calls, hours ascending."""
    _validate(calls)
    load = {}
    for c in calls:
        h = c["t"] // 3600
        row = load.setdefault(h, {"offered": 0, "answered": 0, "abandoned": 0})
        row["offered"] += 1
        row[c["outcome"]] += 1
    return {h: load[h] for h in sorted(load)}


def busiest_hour(calls):
    """Hour with most offered calls; earliest hour on ties; None when no calls."""
    load = hourly_load(calls)
    best = None
    for h, row in load.items():
        if best is None or row["offered"] > load[best]["offered"]:
            best = h
    return best
