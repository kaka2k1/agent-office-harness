"""SLA breach reporting for support tickets with pause intervals. Times are integer minutes."""


def target_for(ticket, targets):
    """SLA minutes for the ticket's priority, or None when it has no SLA."""
    return targets.get(ticket["priority"])


def _merged_pauses(ticket):
    """Validated pauses sorted and merged (touching/overlapping join); end None = open (inf)."""
    spans = []
    for start, end in ticket.get("pauses") or []:
        if end is not None and end < start:
            raise ValueError("pause ends before it starts")
        spans.append((start, end))
    spans.sort(key=lambda p: (p[0], float("inf") if p[1] is None else p[1]))
    merged = []
    for start, end in spans:
        if merged and (merged[-1][1] is None or start <= merged[-1][1]):
            prev_start, prev_end = merged[-1]
            if prev_end is None or end is None:
                new_end = None
            else:
                new_end = max(prev_end, end)
            merged[-1] = (prev_start, new_end)
        else:
            merged.append((start, end))
    return merged


def paused_minutes(ticket, now, respect_pauses=True):
    if not respect_pauses:
        return 0
    stop = ticket["resolved"] if ticket["resolved"] is not None else now
    lo = ticket["opened"]
    total = 0
    for start, end in _merged_pauses(ticket):
        end = stop if end is None else end
        s = max(start, lo)
        e = min(end, stop)
        if e > s:
            total += e - s
    return total


def elapsed(ticket, now, respect_pauses=True):
    stop = ticket["resolved"] if ticket["resolved"] is not None else now
    base = max(0, stop - ticket["opened"])
    if not respect_pauses:
        return base
    return max(0, base - paused_minutes(ticket, now))


def is_breached(ticket, targets, now, respect_pauses=True):
    target = target_for(ticket, targets)
    if target is None:
        return False
    return elapsed(ticket, now, respect_pauses) > target


def time_to_breach(ticket, targets, now, respect_pauses=True):
    """Minutes left before the SLA is breached (negative once over); None without SLA."""
    target = target_for(ticket, targets)
    if target is None:
        return None
    return target - elapsed(ticket, now, respect_pauses)


def breach_report(tickets, targets, now, respect_pauses=True):
    rows = []
    for t in tickets:
        if is_breached(t, targets, now, respect_pauses):
            el = elapsed(t, now, respect_pauses)
            target = target_for(t, targets)
            rows.append({"id": t["id"], "priority": t["priority"], "elapsed": el,
                         "target": target, "over": el - target,
                         "paused": paused_minutes(t, now, respect_pauses)})
    rows.sort(key=lambda r: (-r["over"], r["id"]))
    return rows


def compliance(tickets, targets, now, respect_pauses=True):
    stats = {}
    for t in tickets:
        if target_for(t, targets) is None:
            continue
        s = stats.setdefault(t["priority"], {"total": 0, "breached": 0})
        s["total"] += 1
        if is_breached(t, targets, now, respect_pauses):
            s["breached"] += 1
    out = {}
    for pr in sorted(stats):
        s = stats[pr]
        out[pr] = {"total": s["total"], "breached": s["breached"],
                   "pct_ok": round(100 * (s["total"] - s["breached"]) / s["total"], 1)}
    return out


def deadline(ticket, targets, respect_pauses=True):
    """Latest clock time at which elapsed is still <= target (None: no SLA / open pause)."""
    target = target_for(ticket, targets)
    if target is None:
        return None
    opened = ticket["opened"]
    if not respect_pauses:
        return opened + target
    t = opened
    remaining = target
    for start, end in _merged_pauses(ticket):
        if end is not None and end <= opened:
            continue
        start = max(start, opened)
        gap = start - t
        if gap > remaining:
            return t + remaining
        if end is None:
            return None
        remaining -= max(0, gap)
        t = end
    return t + remaining
