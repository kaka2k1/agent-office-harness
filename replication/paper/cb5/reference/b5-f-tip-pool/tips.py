"""Tip pooling: split a pool of tips (integer cents) between staff in proportion to hours worked."""
from fractions import Fraction


def _frac(x):
    return Fraction(str(x))


def hours_by_person(entries):
    """Total hours per person, in order of first appearance."""
    out = {}
    for e in entries:
        if e["hours"] < 0:
            raise ValueError("negative hours for %s" % e["name"])
        out[e["name"]] = out.get(e["name"], 0) + e["hours"]
    return out


def _largest_remainder(total_cents, weights):
    total_w = sum(weights.values())
    shares = {}
    rems = []
    for name, w in weights.items():
        exact = Fraction(total_cents) * w / total_w
        shares[name] = int(exact)
        rems.append((-(exact - int(exact)), name))
    left = total_cents - sum(shares.values())
    for _, name in sorted(rems)[:left]:
        shares[name] += 1
    return shares


def _weighted_hours(entries, role_weights, min_hours):
    """Return (weights, ineligible): weighted hours per person (0 if below min_hours)."""
    if min_hours < 0:
        raise ValueError("negative min_hours")
    rw = role_weights or {}
    if any(v < 0 for v in rw.values()):
        raise ValueError("negative role weight")
    raw = hours_by_person(entries)
    weighted = {n: Fraction(0) for n in raw}
    for e in entries:
        weighted[e["name"]] += _frac(e["hours"]) * _frac(rw.get(e.get("role"), 1))
    ineligible = sorted(n for n, h in raw.items() if h < min_hours)
    for n in ineligible:
        weighted[n] = Fraction(0)
    return weighted, ineligible


def split_pool(total_cents, entries, role_weights=None, min_hours=0):
    if total_cents < 0:
        raise ValueError("negative pool")
    weights, _ = _weighted_hours(entries, role_weights, min_hours)
    if sum(weights.values()) <= 0:
        raise ValueError("no hours worked")
    return _largest_remainder(total_cents, weights)


def payout_report(total_cents, entries, role_weights=None, min_hours=0):
    shares = split_pool(total_cents, entries, role_weights, min_hours)
    return sorted(shares.items(), key=lambda kv: (-kv[1], kv[0]))


def format_cents(cents):
    return "%d.%02d" % divmod(cents, 100)


def format_payout(report):
    return "\n".join("%s: %s" % (name, format_cents(c)) for name, c in report)


def pool_summary(total_cents, entries, role_weights=None, min_hours=0):
    report = payout_report(total_cents, entries, role_weights, min_hours)
    _, ineligible = _weighted_hours(entries, role_weights, min_hours)
    paid = [r for r in report if r[1] > 0]
    return {"total": total_cents, "recipients": len(paid), "top": report[0][0], "ineligible": ineligible}
