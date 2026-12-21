"""Ordered conversion funnel over a stream of (user, ts, name) events."""
from collections import defaultdict


def _check(steps, window):
    if not steps or len(set(steps)) != len(steps):
        raise ValueError("steps must be non-empty and distinct")
    if window is not None and (isinstance(window, bool) or not isinstance(window, (int, float)) or window < 0):
        raise ValueError("window must be >= 0 or None")


def user_depths(events, steps, window=None):
    _check(steps, window)
    seqs = defaultdict(list)
    for user, ts, name in events:
        seqs[user].append((ts, name))
    depths = {}
    for user, seq in seqs.items():
        seq.sort(key=lambda e: e[0])  # stable: same ts keeps input order
        best = 0
        for a, (t0, name) in enumerate(seq):
            if name != steps[0]:
                continue
            depth = 1
            pos = a
            while depth < len(steps):
                nxt = None
                for j in range(pos + 1, len(seq)):
                    if seq[j][1] == steps[depth]:
                        nxt = j
                        break
                if nxt is None or (window is not None and seq[nxt][0] - t0 > window):
                    break
                pos = nxt
                depth += 1
            best = max(best, depth)
        depths[user] = best
    return depths


def funnel(events, steps, window=None):
    depths = user_depths(events, steps, window)
    counts = [sum(1 for d in depths.values() if d >= i + 1) for i in range(len(steps))]
    rows = []
    for i, name in enumerate(steps):
        if i == 0:
            rate_prev = 1.0 if counts[0] else 0.0
        else:
            rate_prev = round(counts[i] / counts[i - 1], 4) if counts[i - 1] else 0.0
        rate_total = round(counts[i] / counts[0], 4) if counts[0] else 0.0
        rows.append({"step": name, "users": counts[i], "rate_prev": rate_prev, "rate_total": rate_total})
    return rows


def biggest_dropoff(rows):
    """Name of the step (not the first) with the lowest rate_prev; ties -> earliest. None if < 2 steps."""
    if len(rows) < 2:
        return None
    best = min(range(1, len(rows)), key=lambda i: (rows[i]["rate_prev"], i))
    return rows[best]["step"]
