"""Sprint burndown helpers (story points, days numbered 1..days)."""
import math


def ideal_burndown(total, days):
    """Remaining points at the end of day 0..days on a straight line from total to 0 (rounded to 2 decimals)."""
    if total < 0 or days < 1:
        raise ValueError("need total >= 0 and days >= 1")
    return [round(total * (days - d) / days, 2) for d in range(days + 1)]


def remaining_by_day(total, done, days, added=()):
    """Remaining points at the end of day 0..days.

    done / added: iterables of (day, points). Work completed on day d (or scope added on day d) already counts
    in the figure for day d. Entries after `days` are ignored; a day < 1 raises ValueError.
    remaining(d) = total + added up to d - done up to d, never below 0.
    """
    if total < 0 or days < 1:
        raise ValueError("need total >= 0 and days >= 1")
    done = list(done)
    added = list(added)
    for day, _ in done + added:
        if day < 1:
            raise ValueError("day must be >= 1")
    out = []
    for d in range(days + 1):
        gone = sum(p for day, p in done if day <= d)
        plus = sum(p for day, p in added if day <= d)
        out.append(max(0, total + plus - gone))
    return out


def velocity(done_per_sprint, window=3):
    """Mean points per sprint over the LAST `window` sprints (all of them when fewer); 0.0 for no data."""
    if window < 1:
        raise ValueError("window must be >= 1")
    recent = list(done_per_sprint)[-window:]
    if not recent:
        return 0.0
    return sum(recent) / len(recent)


def sprints_to_finish(remaining, vel):
    """Whole sprints needed (rounded UP); 0 when nothing remains; None when work remains but velocity <= 0."""
    if remaining <= 0:
        return 0
    if vel <= 0:
        return None
    return math.ceil(remaining / vel)


def status(total, done, days, day, added=()):
    """'ahead' / 'on_track' / 'behind' at the end of `day`: remaining points compared with the ideal line of the
    ORIGINAL total (exact comparison, no tolerance). Fewer remaining than ideal = ahead."""
    if not 0 <= day <= days:
        raise ValueError("day out of range")
    rem = remaining_by_day(total, done, days, added)[day]
    lhs = rem * days
    rhs = total * (days - day)
    if lhs < rhs:
        return "ahead"
    if lhs > rhs:
        return "behind"
    return "on_track"


def first_zero_day(total, done, days, added=()):
    """First day (1..days) at the end of which nothing remains, or None."""
    rem = remaining_by_day(total, done, days, added)
    for d in range(1, days + 1):
        if rem[d] == 0:
            return d
    return None
