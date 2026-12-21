"""Vaccination-schedule administration: when is the next dose of a series due (dates only, no clinical data).

series = {"name": str, "doses": [{"min_age": days since birth (default 0), "interval": days since the previous dose
          (default 0), "max_age": last day (days since birth) the dose may still be given (optional)}, ...]}
birth / given dates are ISO strings "YYYY-MM-DD"; `given` lists the administered doses in chronological order.
"""
import datetime as dt


def _d(text):
    return dt.date.fromisoformat(text)


def _earliest(series, birth, valid):
    """Earliest date at which dose number len(valid) + 1 may be given."""
    rule = series["doses"][len(valid)]
    day = _d(birth) + dt.timedelta(days=rule.get("min_age", 0))
    if valid:
        day = max(day, _d(valid[-1]) + dt.timedelta(days=rule.get("interval", 0)))
    return day


def _latest(series, birth, valid):
    """Last date at which the next dose may still be given, or None."""
    rule = series["doses"][len(valid)]
    if "max_age" not in rule:
        return None
    return _d(birth) + dt.timedelta(days=rule["max_age"])


def _progress(series, birth, given, grace_days):
    """(valid, invalid) lists of ISO dates."""
    n = len(series["doses"])
    dates = [_d(g) for g in given]
    if dates != sorted(dates):
        raise ValueError("given dates must be chronological")
    if grace_days is None:
        if len(given) > n:
            raise ValueError("more doses given than the series has")
        return list(given), []
    if grace_days < 0:
        raise ValueError("grace_days must be >= 0")
    valid, invalid = [], []
    for g in given:
        if len(valid) == n:
            invalid.append(g)
        elif _d(g) >= _earliest(series, birth, valid) - dt.timedelta(days=grace_days):
            valid.append(g)
        else:
            invalid.append(g)
    return valid, invalid


def invalid_doses(series, birth, given, grace_days=None):
    """Administered dates that do not count (too early by more than grace_days, or beyond the series)."""
    return _progress(series, birth, given, grace_days)[1]


def next_due(series, birth, given, grace_days=None):
    """ISO date of the earliest next dose, or None when the series is complete or the next dose is aged out."""
    valid, _ = _progress(series, birth, given, grace_days)
    if len(valid) == len(series["doses"]):
        return None
    earliest, latest = _earliest(series, birth, valid), _latest(series, birth, valid)
    if latest is not None and earliest > latest:
        return None
    return earliest.isoformat()


def status(series, birth, given, today, grace_days=None):
    """'complete', 'aged_out', 'due' or 'waiting'."""
    valid, _ = _progress(series, birth, given, grace_days)
    if len(valid) == len(series["doses"]):
        return "complete"
    earliest, latest, now = _earliest(series, birth, valid), _latest(series, birth, valid), _d(today)
    if latest is not None and (earliest > latest or now > latest):
        return "aged_out"
    return "due" if now >= earliest else "waiting"


def schedule(series, birth, given, grace_days=None):
    """One entry per dose: {"dose": n, "date": iso or None, "given": bool}; missing doses are projected as if
    each earlier dose were given on its earliest date; an aged-out dose and all later ones have date None."""
    valid, _ = _progress(series, birth, given, grace_days)
    dates, out, aged = list(valid), [], False
    for i in range(len(series["doses"])):
        if i < len(valid):
            out.append({"dose": i + 1, "date": valid[i], "given": True})
            continue
        earliest, latest = _earliest(series, birth, dates), _latest(series, birth, dates)
        if aged or (latest is not None and earliest > latest):
            aged = True
            out.append({"dose": i + 1, "date": None, "given": False})
            dates.append(dates[-1] if dates else birth)
        else:
            dates.append(earliest.isoformat())
            out.append({"dose": i + 1, "date": earliest.isoformat(), "given": False})
    return out


def due_list(patients, today, grace_days=None):
    """Sorted ids of the patients whose next dose is due. patient = {"id", "birth", "given", "series"}."""
    return sorted(p["id"] for p in patients
                  if status(p["series"], p["birth"], p["given"], today, grace_days) == "due")
