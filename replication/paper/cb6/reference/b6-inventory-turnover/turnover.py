"""Inventory turnover metrics from daily stock snapshots (integer cents at cost)."""
import calendar
from datetime import date


def _prep(records):
    if not records:
        raise ValueError("no records")
    seen, out = set(), []
    for r in records:
        if r["on_hand_value"] < 0 or r["cogs"] < 0:
            raise ValueError("values must be >= 0")
        if r["date"] in seen:
            raise ValueError("duplicate date: %s" % r["date"])
        seen.add(r["date"])
        out.append(r)
    return sorted(out, key=lambda r: r["date"])


def _avg(rs):
    return sum(r["on_hand_value"] for r in rs) / len(rs)


def span_days(records):
    rs = _prep(records)
    return (date.fromisoformat(rs[-1]["date"]) - date.fromisoformat(rs[0]["date"])).days + 1


def average_inventory(records):
    return round(_avg(_prep(records)), 2)


def turnover_ratio(records):
    rs = _prep(records)
    avg = _avg(rs)
    if avg == 0:
        return None
    return round(sum(r["cogs"] for r in rs) / avg, 4)


def annualized_turns(records, days_in_year=365):
    rs = _prep(records)
    avg = _avg(rs)
    if avg == 0:
        return None
    return round(sum(r["cogs"] for r in rs) / avg * days_in_year / span_days(rs), 4)


def days_inventory_outstanding(records):
    rs = _prep(records)
    cogs = sum(r["cogs"] for r in rs)
    if cogs == 0:
        return None
    return round(_avg(rs) * span_days(rs) / cogs, 2)


def gmroi(records, revenue):
    if revenue < 0:
        raise ValueError("revenue must be >= 0")
    rs = _prep(records)
    avg = _avg(rs)
    if avg == 0:
        return None
    return round((revenue - sum(r["cogs"] for r in rs)) / avg, 4)


def by_month(records):
    groups = {}
    for r in _prep(records):
        groups.setdefault(r["date"][:7], []).append(r)
    out = {}
    for month, rs in sorted(groups.items()):
        days = calendar.monthrange(int(month[:4]), int(month[5:7]))[1]
        avg = _avg(rs)
        cogs = sum(r["cogs"] for r in rs)
        out[month] = {
            "avg_inventory": round(avg, 2),
            "cogs": cogs,
            "turns": round(cogs / avg, 4) if avg else None,
            "dio": round(avg * days / cogs, 2) if cogs else None,
        }
    return out
