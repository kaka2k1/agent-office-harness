import datetime as _dt

_PATTERN = [4, 4, 5] * 4


def fy_start(year):
    d = _dt.date(year, 1, 1)
    return d + _dt.timedelta(days=(7 - d.weekday()) % 7)


def weeks_in_year(year):
    return (fy_start(year + 1) - fy_start(year)).days // 7


def _period_weeks(year):
    w = list(_PATTERN)
    if weeks_in_year(year) == 53:
        w[11] += 1
    return w


def period_calendar(year):
    start = fy_start(year)
    out = []
    for i, w in enumerate(_period_weeks(year)):
        end = start + _dt.timedelta(days=7 * w - 1)
        out.append((i + 1, start, end, w))
        start = end + _dt.timedelta(days=1)
    return out


def period_range(year, period):
    if isinstance(period, bool) or not isinstance(period, int) or not 1 <= period <= 12:
        raise ValueError("period must be 1..12")
    _, s, e, _ = period_calendar(year)[period - 1]
    return (s, e)


def locate(d):
    if isinstance(d, _dt.datetime):
        d = d.date()
    if not isinstance(d, _dt.date):
        raise TypeError("expected a date")
    y = d.year
    if d < fy_start(y):
        y -= 1
    week_of_year = (d - fy_start(y)).days // 7 + 1
    for p, s, e, w in period_calendar(y):
        if s <= d <= e:
            return {
                "fy": y,
                "quarter": (p - 1) // 3 + 1,
                "period": p,
                "week_of_period": (d - s).days // 7 + 1,
                "week_of_year": week_of_year,
            }
    raise ValueError("date outside fiscal year")  # unreachable
