"""Parking fees. Money is integer cents, times are integer minutes."""

MINUTES_PER_DAY = 1440


def format_duration(minutes):
    """'2h05' style text for a duration in minutes."""
    if minutes < 0:
        raise ValueError("negative duration")
    return "%dh%02d" % divmod(minutes, 60)


def _check_grace(grace_minutes):
    if grace_minutes < 0:
        raise ValueError("negative grace")


def fee(minutes, rate_cents, daily_cap=None, grace_minutes=0):
    """Fee for a stay of `minutes`: every started hour is billed.

    With daily_cap, each started block of 24h is capped separately.
    A stay of at most grace_minutes is free.
    """
    _check_grace(grace_minutes)
    if minutes < 0:
        raise ValueError("negative duration")
    if minutes == 0 or minutes <= grace_minutes:
        return 0
    if daily_cap is None:
        return -(-minutes // 60) * rate_cents
    days, rest = divmod(minutes, MINUTES_PER_DAY)
    total = days * daily_cap
    if rest:
        total += min(daily_cap, -(-rest // 60) * rate_cents)
    return total


def ticket_fee(ticket, rate_cents, daily_cap=None, grace_minutes=0):
    _check_grace(grace_minutes)
    duration = ticket["exit"] - ticket["entry"]
    if duration < 0:
        raise ValueError("exit before entry")
    return fee(duration, rate_cents, daily_cap, grace_minutes)


def parking_report(tickets, rate_cents, daily_cap=None, grace_minutes=0):
    _check_grace(grace_minutes)
    by_plate = {}
    total = 0
    grace_free = 0
    for t in tickets:
        amount = ticket_fee(t, rate_cents, daily_cap, grace_minutes)
        duration = t["exit"] - t["entry"]
        if 0 < duration <= grace_minutes:
            grace_free += 1
        by_plate[t["plate"]] = by_plate.get(t["plate"], 0) + amount
        total += amount
    return {"count": len(tickets), "total": total, "by_plate": by_plate, "grace_free": grace_free}


def latest_free_exit(entry, grace_minutes=0):
    _check_grace(grace_minutes)
    return entry + grace_minutes
