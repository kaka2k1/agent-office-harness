"""On-call rotation with overrides."""
from datetime import timedelta


def _check(people, start, shift_days):
    if not people:
        raise ValueError("no people")
    if shift_days < 1:
        raise ValueError("shift_days must be >= 1")


def who_is_oncall(people, start, shift_days, day, overrides=()):
    """People take turns, shift_days days each, starting at `start`.

    overrides: sequence of (first_day, last_day, name), both ends inclusive; when several
    overrides cover the same day the LAST one in the sequence wins.
    """
    _check(people, start, shift_days)
    if day < start:
        raise ValueError("day before rotation start")
    for first, last, name in reversed(list(overrides)):
        if first <= day <= last:
            return name
    return people[((day - start).days // shift_days) % len(people)]


def _days(first, last):
    d = first
    while d <= last:
        yield d
        d += timedelta(days=1)


def schedule(people, start, shift_days, first, last, overrides=()):
    """[(from_day, to_day, name)]: maximal runs of consecutive days with the same on-call person."""
    _check(people, start, shift_days)
    if last < first:
        raise ValueError("last before first")
    runs = []
    for d in _days(first, last):
        who = who_is_oncall(people, start, shift_days, d, overrides)
        if runs and runs[-1][2] == who:
            runs[-1] = (runs[-1][0], d, who)
        else:
            runs.append((d, d, who))
    return runs


def load(people, start, shift_days, first, last, overrides=()):
    """name -> number of days on call in [first, last]; everyone in `people` is listed (0 if never)."""
    counts = {p: 0 for p in people}
    for frm, to, who in schedule(people, start, shift_days, first, last, overrides):
        counts[who] = counts.get(who, 0) + (to - frm).days + 1
    return counts


def handovers(people, start, shift_days, first, last, overrides=()):
    """[(day, from_name, to_name)] for each day in (first, last] where the on-call person differs from the previous day."""
    runs = schedule(people, start, shift_days, first, last, overrides)
    return [(runs[i][0], runs[i - 1][2], runs[i][2]) for i in range(1, len(runs))]
