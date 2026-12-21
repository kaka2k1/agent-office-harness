"""Class timetable checks: clashes, free slots and daily load.

A session is {"id": str, "day": "Mon".."Sun", "start": "HH:MM", "end": "HH:MM"} plus optional
"building" (str) and "weeks" ("all" | "odd" | "even").
"""

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WEEK_KINDS = ("all", "odd", "even")


def to_min(text):
    if (not isinstance(text, str) or len(text) != 5 or text[2] != ":" or not (text[:2] + text[3:]).isdigit()
            or int(text[:2]) > 23 or int(text[3:]) > 59):
        raise ValueError("bad time: %r" % (text,))
    return int(text[:2]) * 60 + int(text[3:])


def to_hhmm(minutes):
    return "%02d:%02d" % divmod(minutes, 60)


def _norm(s):
    if s["day"] not in DAYS:
        raise ValueError("bad day: %r" % (s["day"],))
    start, end = to_min(s["start"]), to_min(s["end"])
    if start >= end:
        raise ValueError("session %s must end after it starts" % s["id"])
    weeks = s.get("weeks", "all")
    if weeks not in WEEK_KINDS:
        raise ValueError("bad weeks: %r" % (weeks,))
    return {"id": s["id"], "day": s["day"], "start": start, "end": end, "weeks": weeks,
            "building": s.get("building")}


def _check_travel(travel):
    if travel < 0:
        raise ValueError("travel must be >= 0")


def overlaps(a, b, travel=0):
    """Two sessions clash when they are on the same day, run in intersecting weeks and share some time
    (touching is fine); sessions in two different known buildings also need `travel` minutes between them."""
    _check_travel(travel)
    x, y = _norm(a), _norm(b)
    if x["day"] != y["day"]:
        return False
    if "all" not in (x["weeks"], y["weeks"]) and x["weeks"] != y["weeks"]:
        return False
    pad = travel if x["building"] and y["building"] and x["building"] != y["building"] else 0
    return x["start"] < y["end"] + pad and y["start"] < x["end"] + pad


def conflicts(sessions, travel=0):
    """Sorted list of (id1, id2) with id1 < id2 for every clashing pair."""
    _check_travel(travel)
    out = []
    for i, a in enumerate(sessions):
        for b in sessions[i + 1:]:
            if overlaps(a, b, travel):
                out.append(tuple(sorted((a["id"], b["id"]))))
    return sorted(out)


def can_add(sessions, new, travel=0):
    _check_travel(travel)
    return not any(overlaps(s, new, travel) for s in sessions)


def _active(sessions, week):
    if week is None:
        return list(sessions)
    if not isinstance(week, int) or week < 1:
        raise ValueError("week must be None or an int >= 1")
    kind = "odd" if week % 2 else "even"
    return [s for s in sessions if _norm(s)["weeks"] in ("all", kind)]


def _merged(sessions, day, week=None):
    spans = sorted((n["start"], n["end"]) for n in map(_norm, _active(sessions, week)) if n["day"] == day)
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def free_slots(sessions, day, open_="08:00", close="18:00", week=None):
    """Free gaps of the day inside [open_, close] as (start, end) "HH:MM" pairs; empty gaps are left out."""
    lo, hi = to_min(open_), to_min(close)
    slots, cursor = [], lo
    for start, end in _merged(sessions, day, week):
        if start > cursor:
            slots.append((to_hhmm(cursor), to_hhmm(min(start, hi))))
        cursor = max(cursor, end)
        if cursor >= hi:
            break
    if cursor < hi:
        slots.append((to_hhmm(cursor), to_hhmm(hi)))
    return slots


def day_load(sessions, week=None):
    """{day: scheduled minutes}; overlapping sessions are counted once."""
    return {d: sum(e - s for s, e in _merged(sessions, d, week)) for d in DAYS if _merged(sessions, d, week)}
