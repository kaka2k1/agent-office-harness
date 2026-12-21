"""Attendance / timesheet rounding. Times are 'HH:MM' strings."""

DAY = 1440
BREAK_AFTER = 360      # minutes worked (strictly more than this) -> unpaid break
BREAK_MINUTES = 30
WEEK_LIMIT = 2400      # 40 h


def to_minutes(hhmm):
    """'HH:MM' -> minutes since midnight. ValueError for anything invalid."""
    if not isinstance(hhmm, str):
        raise ValueError("time must be a string")
    parts = hhmm.split(":")
    if len(parts) != 2 or len(parts[0]) != 2 or len(parts[1]) != 2:
        raise ValueError("bad time format: %r" % hhmm)
    if not (parts[0].isdigit() and parts[1].isdigit()):
        raise ValueError("bad time format: %r" % hhmm)
    h, m = int(parts[0]), int(parts[1])
    if h > 23 or m > 59:
        raise ValueError("time out of range: %r" % hhmm)
    return h * 60 + m


def round_in(minutes, step=15, grace=5):
    """Clock-in: within `grace` minutes after a step boundary snaps back to it,
    otherwise rounds UP to the next boundary."""
    r = minutes % step
    if r == 0:
        return minutes
    if r <= grace:
        return minutes - r
    return minutes + step - r


def round_out(minutes, step=15):
    """Clock-out always rounds DOWN to the previous step boundary."""
    return minutes - minutes % step


def worked_minutes(clock_in, clock_out, step=15, grace=5):
    """Paid minutes for one shift (overnight shifts allowed)."""
    t_in = to_minutes(clock_in)
    t_out = to_minutes(clock_out)
    if t_out < t_in:
        t_out += DAY
    total = round_out(t_out, step) - round_in(t_in, step, grace)
    if total < 0:
        total = 0
    if total > BREAK_AFTER:
        total -= BREAK_MINUTES
    return total


def format_hhmm(minutes):
    """485 -> '8:05' (hours not zero padded, minutes always 2 digits)."""
    if minutes < 0:
        raise ValueError("negative minutes")
    return "%d:%02d" % (minutes // 60, minutes % 60)


def week_summary(entries, step=15, grace=5):
    """entries: list of {"day", "in", "out"}. Several entries on one day add up."""
    days = {}
    for e in entries:
        m = worked_minutes(e["in"], e["out"], step, grace)
        days[e["day"]] = days.get(e["day"], 0) + m
    total = sum(days.values())
    return {"days": days, "total": total, "overtime": max(0, total - WEEK_LIMIT)}
