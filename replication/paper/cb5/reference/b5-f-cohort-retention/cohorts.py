"""Cohort retention from a user activity log (events: {"user", "date": "YYYY-MM-DD"}); monthly or ISO-weekly."""
from datetime import date, timedelta


def month_of(text):
    d = date.fromisoformat(text)
    return "%04d-%02d" % (d.year, d.month)


def _check_period(period):
    if period not in ("month", "week"):
        raise ValueError("period must be 'month' or 'week'")


def _index(text, period):
    """Integer index of the period containing the ISO date `text`; consecutive periods differ by 1."""
    d = date.fromisoformat(text)
    if period == "month":
        return d.year * 12 + d.month - 1
    monday = d - timedelta(days=d.weekday())
    return (monday.toordinal() - 1) // 7


def _label(index, period):
    if period == "month":
        return "%04d-%02d" % (index // 12, index % 12 + 1)
    year, week, _ = date.fromordinal(index * 7 + 1).isocalendar()
    return "%04d-W%02d" % (year, week)


def first_seen(events):
    """user -> earliest ISO date string of that user's events."""
    out = {}
    for e in events:
        if e["user"] not in out or e["date"] < out[e["user"]]:
            out[e["user"]] = e["date"]
    return out


def cohort_of(events, period="month"):
    """user -> cohort key = period (month or ISO week) of the user's first event."""
    _check_period(period)
    return {user: _label(_index(d, period), period) for user, d in first_seen(events).items()}


def cohort_sizes(events, period="month", min_size=1):
    """cohort -> number of users, cohorts in ascending order; cohorts smaller than min_size are left out."""
    if min_size < 1:
        raise ValueError("min_size must be >= 1")
    _check_period(period)
    counts = {}
    for user, d in first_seen(events).items():
        idx = _index(d, period)
        counts[idx] = counts.get(idx, 0) + 1
    return {_label(i, period): n for i, n in sorted(counts.items()) if n >= min_size}


def retention_table(events, period="month", min_size=1, max_periods=None):
    """cohort -> [users of the cohort active in period cohort+k for k = 0..K], K up to the LAST period present
    anywhere in the data. Cohorts below min_size are left out; rows are cut to max_periods entries."""
    _check_period(period)
    if min_size < 1:
        raise ValueError("min_size must be >= 1")
    if max_periods is not None and max_periods < 1:
        raise ValueError("max_periods must be >= 1")
    if not events:
        return {}
    first = {u: _index(d, period) for u, d in first_seen(events).items()}
    act = {}
    for e in events:
        act.setdefault(e["user"], set()).add(_index(e["date"], period))
    last = max(i for periods in act.values() for i in periods)
    sizes = {}
    for start in first.values():
        sizes[start] = sizes.get(start, 0) + 1
    table = {}
    for user, start in first.items():
        if sizes[start] < min_size:
            continue
        row = table.setdefault(start, [0] * (last - start + 1))
        for i in act[user]:
            row[i - start] += 1
    out = {}
    for start in sorted(table):
        row = table[start]
        out[_label(start, period)] = row if max_periods is None else row[:max_periods]
    return out


def retention_pct(events, period="month", min_size=1, max_periods=None):
    """Same shape as retention_table but percentages of the cohort size, rounded to 1 decimal."""
    sizes = cohort_sizes(events, period, min_size)
    table = retention_table(events, period, min_size, max_periods)
    return {c: [round(n * 100 / sizes[c], 1) for n in row] for c, row in table.items()}


def format_table(table):
    return "\n".join("%s: %s" % (c, " ".join(str(v) for v in row)) for c, row in table.items())
