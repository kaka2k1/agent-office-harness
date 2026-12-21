"""Chuoi ngay lien tiep (streak) cua mot thoi quen. days = list 'YYYY-MM-DD' (co the trung, khong can sap xep)."""
import datetime


def parse(d):
    return datetime.date.fromisoformat(d)


def _skip(skip_weekdays):
    skip = set(skip_weekdays)
    if any(not isinstance(w, int) or not 0 <= w <= 6 for w in skip):
        raise ValueError("weekday must be 0..6")
    if len(skip) == 7:
        raise ValueError("cannot skip every weekday")
    return skip


def _check(grace, skip_weekdays):
    if grace < 0:
        raise ValueError("grace must be >= 0")
    return _skip(skip_weekdays)


def _dates(days, today=None):
    """Tap ngay khac nhau da sap xep; neu co today thi bo ngay SAU today."""
    out = sorted({parse(d) for d in days})
    if today is not None:
        t = parse(today)
        out = [d for d in out if d <= t]
    return out


def _missed(a, b, skip):
    """So ngay NGHIEM NGAT giua a va b khong thuoc skip."""
    n = 0
    d = a + datetime.timedelta(days=1)
    while d < b:
        if d.weekday() not in skip:
            n += 1
        d += datetime.timedelta(days=1)
    return n


def streak_runs(days, today=None, grace=0, skip_weekdays=()):
    """List (bat_dau, ket_thuc, so_ngay_co_hoat_dong) cac chuoi, theo thu tu thoi gian."""
    skip = _check(grace, skip_weekdays)
    runs = []
    for d in _dates(days, today):
        if runs and _missed(runs[-1][1], d, skip) <= grace:
            runs[-1][1] = d
            runs[-1][2] += 1
        else:
            runs.append([d, d, 1])
    return [(a.isoformat(), b.isoformat(), n) for a, b, n in runs]


def longest_streak(days, today=None, grace=0, skip_weekdays=()):
    return max((n for _a, _b, n in streak_runs(days, today, grace, skip_weekdays)), default=0)


def is_active(days, today, grace=0, skip_weekdays=()):
    """Chuoi con song neu hom nay chua tinh la ngay bo lo: so ngay bo lo giua hoat dong cuoi va today <= grace."""
    skip = _check(grace, skip_weekdays)
    ds = _dates(days, today)
    return bool(ds) and _missed(ds[-1], parse(today), skip) <= grace


def current_streak(days, today, grace=0, skip_weekdays=()):
    if not is_active(days, today, grace, skip_weekdays):
        return 0
    return streak_runs(days, today, grace, skip_weekdays)[-1][2]


def summary(days, today, grace=0, skip_weekdays=()):
    return {"current": current_streak(days, today, grace, skip_weekdays),
            "longest": longest_streak(days, today, grace, skip_weekdays),
            "active_days": len(_dates(days, today))}


def deadline(days, today, grace=0, skip_weekdays=()):
    """Ngay cuoi cung (iso) ma chuoi hien tai con song neu chua co hoat dong moi; khong co hoat dong <= today -> None."""
    skip = _check(grace, skip_weekdays)
    ds = _dates(days, today)
    if not ds:
        return None
    last = ds[-1]
    x = last
    while _missed(last, x + datetime.timedelta(days=1), skip) <= grace:
        x += datetime.timedelta(days=1)
    return x.isoformat()
