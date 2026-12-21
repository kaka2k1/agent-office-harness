"""Employee length-of-service helpers."""
import calendar
import datetime


def add_months(d, k):
    total = d.year * 12 + (d.month - 1) + k
    y, m = divmod(total, 12)
    m += 1
    last = calendar.monthrange(y, m)[1]
    return datetime.date(y, m, min(d.day, last))


def completed_service(hire, on):
    if on < hire:
        raise ValueError("on is before hire")
    k = (on.year - hire.year) * 12 + (on.month - hire.month)
    if add_months(hire, k) > on:
        k -= 1
    return k // 12, k % 12, (on - add_months(hire, k)).days


def years_of_service(hire, on):
    return completed_service(hire, on)[0]


def next_milestone(hire, on, milestones=(1, 5, 10, 15, 20, 25)):
    for y in sorted(set(milestones)):
        d = add_months(hire, 12 * y)
        if d > on:
            return y, d
    return None


def awards_due(hire, start, end, milestones=(1, 5, 10, 15, 20, 25)):
    if start > end:
        raise ValueError("start after end")
    out = []
    for y in sorted(set(milestones)):
        d = add_months(hire, 12 * y)
        if start <= d <= end:
            out.append((y, d))
    out.sort(key=lambda t: t[1])
    return out


def is_anniversary(hire, on):
    if on <= hire:
        return False
    y = on.year - hire.year
    return y >= 1 and add_months(hire, 12 * y) == on
