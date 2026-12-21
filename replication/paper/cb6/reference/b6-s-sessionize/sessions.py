"""Sessionization of user events."""
from collections import defaultdict


def sessionize(events, gap, max_duration=None):
    if isinstance(gap, bool) or not isinstance(gap, (int, float)) or gap <= 0:
        raise ValueError("gap must be > 0")
    if max_duration is not None and (isinstance(max_duration, bool) or not isinstance(max_duration, (int, float)) or max_duration < 0):
        raise ValueError("max_duration must be >= 0")
    by_user = defaultdict(list)
    for user, ts in events:
        by_user[user].append(ts)
    sessions = []
    for user, stamps in by_user.items():
        stamps.sort()
        start = prev = stamps[0]
        count = 1
        for ts in stamps[1:]:
            new = ts - prev > gap or (max_duration is not None and ts - start > max_duration)
            if new:
                sessions.append({"user": user, "start": start, "end": prev, "count": count})
                start = ts
                count = 0
            prev = ts
            count += 1
        sessions.append({"user": user, "start": start, "end": prev, "count": count})
    sessions.sort(key=lambda s: (s["start"], s["user"]))
    return sessions


def user_stats(sessions):
    out = {}
    for s in sessions:
        d = out.setdefault(s["user"], {"sessions": 0, "total_time": 0, "events": 0})
        d["sessions"] += 1
        d["total_time"] += s["end"] - s["start"]
        d["events"] += s["count"]
    return out


def active_users(sessions, t):
    return len({s["user"] for s in sessions if s["start"] <= t <= s["end"]})


def peak_concurrency(sessions):
    points = []
    for s in sessions:
        points.append((s["start"], 0))   # start before end at the same instant
        points.append((s["end"], 1))
    points.sort()
    cur = best = 0
    for _, kind in points:
        if kind == 0:
            cur += 1
            best = max(best, cur)
        else:
            cur -= 1
    return best
