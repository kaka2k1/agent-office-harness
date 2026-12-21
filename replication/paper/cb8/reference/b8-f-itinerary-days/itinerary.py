"""Day-trip itinerary planner. Times are 'HH:MM' strings, durations are minutes.

An activity is {"name": str, "minutes": int}. A schedule entry is
{"name": str, "start": "HH:MM", "end": "HH:MM"}.
"""


def parse_hhmm(text):
    """'09:30' -> 570. '24:00' (1440) is allowed as an end of day, nothing later."""
    parts = text.split(":")
    if len(parts) != 2 or not all(p.isdigit() and len(p) == 2 for p in parts):
        raise ValueError("bad time %r" % text)
    h, m = int(parts[0]), int(parts[1])
    if m > 59 or h > 24 or (h == 24 and m != 0):
        raise ValueError("bad time %r" % text)
    return h * 60 + m


def fmt_hhmm(minutes):
    if minutes < 0 or minutes > 1440:
        raise ValueError("minutes out of range")
    return "%02d:%02d" % divmod(minutes, 60)


def _limit(day_end):
    return None if day_end is None else parse_hhmm(day_end)


def plan_day(activities, start="09:00", buffer=0, day_end=None):
    """Schedule starting at `start`, `buffer` minutes between consecutive activities."""
    if buffer < 0:
        raise ValueError("buffer must be >= 0")
    limit = _limit(day_end)
    t = parse_hhmm(start)
    out = []
    for a in activities:
        if a["minutes"] <= 0:
            raise ValueError("minutes must be positive")
        if out:
            t += buffer
        end = t + a["minutes"]
        if end > 1440 or (limit is not None and end > limit):
            raise ValueError("%s does not fit in the day" % a["name"])
        out.append({"name": a["name"], "start": fmt_hhmm(t), "end": fmt_hhmm(end)})
        t = end
    return out


def day_summary(entries):
    """count, busy_minutes (sum of activity lengths), gap_minutes (idle time between
    the first start and the last end), first_start, last_end."""
    if not entries:
        return {"count": 0, "busy_minutes": 0, "gap_minutes": 0,
                "first_start": None, "last_end": None}
    busy = sum(parse_hhmm(e["end"]) - parse_hhmm(e["start"]) for e in entries)
    span = parse_hhmm(entries[-1]["end"]) - parse_hhmm(entries[0]["start"])
    return {"count": len(entries), "busy_minutes": busy, "gap_minutes": span - busy,
            "first_start": entries[0]["start"], "last_end": entries[-1]["end"]}


def plan_trip(activities, per_day=3, start="09:00", buffer=0, day_end=None):
    """Split the activities, in order, into days."""
    if per_day < 1:
        raise ValueError("per_day must be >= 1")
    if buffer < 0:
        raise ValueError("buffer must be >= 0")
    limit = _limit(day_end)
    start_min = parse_hhmm(start)
    days = []
    cur = []
    cur_end = 0
    for a in activities:
        mins = a["minutes"]
        if mins <= 0:
            raise ValueError("minutes must be positive")
        t = cur_end + buffer if cur else start_min
        fits = len(cur) < per_day and (limit is None or t + mins <= limit)
        if cur and not fits:
            days.append(cur)
            cur = []
            t = start_min
        if t + mins > 1440 or (limit is not None and t + mins > limit):
            raise ValueError("%s does not fit in a day" % a["name"])
        cur.append({"name": a["name"], "start": fmt_hhmm(t), "end": fmt_hhmm(t + mins)})
        cur_end = t + mins
    if cur:
        days.append(cur)
    return days


def trip_summary(days):
    sums = [day_summary(d) for d in days]
    return {"days": len(days),
            "activities": sum(s["count"] for s in sums),
            "busy_minutes": sum(s["busy_minutes"] for s in sums),
            "gap_minutes": sum(s["gap_minutes"] for s in sums)}


def render_trip(activities, per_day=3, start="09:00", buffer=0, day_end=None):
    """['Day 1: 09:00-10:30 Museum; 10:30-11:30 Lunch', ...]"""
    lines = []
    for i, day in enumerate(plan_trip(activities, per_day, start, buffer, day_end)):
        items = ["%s-%s %s" % (e["start"], e["end"], e["name"]) for e in day]
        lines.append("Day %d: %s" % (i + 1, "; ".join(items)))
    return lines
