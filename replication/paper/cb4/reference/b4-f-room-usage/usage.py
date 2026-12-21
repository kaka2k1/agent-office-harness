"""Meeting-room usage report. Times are integer minutes from day 0, 00:00 (no timezones)."""

BUCKET = 60
DAY = 1440


def _check(s):
    if s["start"] < 0 or s["end"] <= s["start"]:
        raise ValueError("bad session: %r" % (s,))


def _check_bucket(bucket_minutes):
    if not isinstance(bucket_minutes, int) or isinstance(bucket_minutes, bool) \
            or bucket_minutes <= 0 or DAY % bucket_minutes:
        raise ValueError("bucket_minutes must be a positive divisor of 1440")


def overlap(a0, a1, b0, b1):
    return max(0, min(a1, b1) - max(a0, b0))


def usage_by_bucket(sessions, bucket_minutes=BUCKET):
    """{bucket_index: occupied minutes}, only buckets with minutes > 0, ascending."""
    _check_bucket(bucket_minutes)
    out = {}
    for s in sessions:
        _check(s)
        for i in range(s["start"] // bucket_minutes, (s["end"] - 1) // bucket_minutes + 1):
            out[i] = out.get(i, 0) + overlap(s["start"], s["end"], i * bucket_minutes, (i + 1) * bucket_minutes)
    return dict(sorted(out.items()))


def busiest_bucket(sessions, bucket_minutes=BUCKET):
    """(index, minutes) of the busiest bucket; ties -> smaller index; None if no sessions."""
    usage = usage_by_bucket(sessions, bucket_minutes)
    best = None
    for idx, minutes in usage.items():
        if best is None or minutes > best[1]:
            best = (idx, minutes)
    return best


def bucket_label(idx, bucket_minutes=BUCKET):
    _check_bucket(bucket_minutes)
    start = idx * bucket_minutes
    day, rem = divmod(start, DAY)
    end = rem + bucket_minutes
    return "D%d %02d:%02d-%02d:%02d" % (day, rem // 60, rem % 60, end // 60, end % 60)


def room_report(sessions, bucket_minutes=BUCKET):
    _check_bucket(bucket_minutes)
    rooms = {}
    for s in sessions:
        _check(s)
        rooms.setdefault(s["room"], []).append(s)
    return {
        room: {
            "minutes": sum(s["end"] - s["start"] for s in items),
            "sessions": len(items),
            "buckets": usage_by_bucket(items, bucket_minutes),
        }
        for room, items in sorted(rooms.items())
    }


def heatmap(sessions, bucket_minutes=BUCKET):
    """Dense per-room minutes per bucket between the first and last touched bucket."""
    _check_bucket(bucket_minutes)
    if not sessions:
        return {"first": None, "rooms": {}}
    per_room = {}
    for s in sessions:
        per_room.setdefault(s["room"], []).append(s)
    usage = {room: usage_by_bucket(items, bucket_minutes) for room, items in per_room.items()}
    first = min(min(u) for u in usage.values())
    last = max(max(u) for u in usage.values())
    rooms = {room: [usage[room].get(i, 0) for i in range(first, last + 1)] for room in sorted(usage)}
    return {"first": first, "rooms": rooms}
