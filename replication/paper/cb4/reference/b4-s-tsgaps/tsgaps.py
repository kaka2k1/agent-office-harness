"""Phat hien va lap khoang trong chuoi thoi gian."""

MODES = ("ffill", "linear", "null")


def _check_interval(interval):
    if isinstance(interval, bool) or not isinstance(interval, int) or interval <= 0:
        raise ValueError("interval must be a positive int")


def detect_gaps(timestamps, interval):
    _check_interval(interval)
    ts = sorted(set(timestamps))
    gaps = []
    for a, b in zip(ts, ts[1:]):
        missing = (b - a - 1) // interval
        if missing > 0:
            gaps.append((a, b, missing))
    return gaps


def _dedupe_sorted(points):
    last = {}
    for ts, value in points:
        last[ts] = value
    return [(ts, last[ts]) for ts in sorted(last)]


def fill_gaps(points, interval, mode="ffill", max_missing=None):
    _check_interval(interval)
    if mode not in MODES:
        raise ValueError("unknown mode %r" % (mode,))
    pts = _dedupe_sorted(points)
    out = []
    for i, (ts, value) in enumerate(pts):
        out.append((ts, value))
        if i + 1 == len(pts):
            break
        nts, nvalue = pts[i + 1]
        missing = (nts - ts - 1) // interval
        if missing <= 0 or (max_missing is not None and missing > max_missing):
            continue
        for k in range(1, missing + 1):
            t = ts + k * interval
            if mode == "ffill":
                v = value
            elif mode == "null":
                v = None
            else:
                if value is None or nvalue is None:
                    v = None
                else:
                    v = value + (nvalue - value) * (t - ts) / (nts - ts)
            out.append((t, v))
    return out


def coverage(points, interval, start, end):
    _check_interval(interval)
    present = {ts for ts, _ in points}
    slots = list(range(start, end + 1, interval))
    if not slots:
        return 1.0
    return sum(1 for s in slots if s in present) / len(slots)
