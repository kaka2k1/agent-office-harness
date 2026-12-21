"""Lich tuoi cay: cac vung (zone) tuoi lan luot tren mot may bom.

zones = {ten: {"minutes": int, "days": [0..6] (0 = thu hai)}}
Moi ngay cac vung co lich tuoi chay NOI TIEP nhau theo thu tu ten tang dan, bat dau tu gio 'start'.
"""
import math


def to_minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def to_hhmm(total):
    return "%02d:%02d" % (total // 60, total % 60)


def _order(zones):
    return sorted(zones, key=lambda n: (-zones[n].get("priority", 0), n))


def _adjusted(minutes, rain_mm, skip_mm):
    """Giam phut tuoi theo luong mua; half up."""
    if skip_mm is None or rain_mm == 0:
        return minutes
    return int(math.floor(minutes * (skip_mm - rain_mm) / skip_mm + 0.5))


def plan_day(zones, weekday, start="05:00", rain_mm=0.0, skip_mm=None, max_minutes=None):
    """List (zone, bat_dau, ket_thuc) dang 'HH:MM'. Ket thuc qua 24:00 -> ValueError."""
    if rain_mm < 0:
        raise ValueError("rain_mm must be >= 0")
    if skip_mm is not None and skip_mm <= 0:
        raise ValueError("skip_mm must be > 0")
    if max_minutes is not None and max_minutes < 0:
        raise ValueError("max_minutes must be >= 0")
    if skip_mm is not None and rain_mm >= skip_mm:
        return []
    t = to_minutes(start)
    remaining = max_minutes
    plan = []
    for name in _order(zones):
        z = zones[name]
        if weekday not in z["days"]:
            continue
        m = _adjusted(z["minutes"], rain_mm, skip_mm)
        if remaining is not None:
            m = min(m, remaining)
            remaining -= m
        if m <= 0:
            continue
        end = t + m
        if end > 24 * 60:
            raise ValueError("schedule overflows midnight at %s" % name)
        plan.append((name, to_hhmm(t), to_hhmm(end)))
        t = end
    return plan


def plan_week(zones, start="05:00", rain=None, skip_mm=None, max_minutes=None):
    """weekday (0..6) -> plan_day; rain = dict weekday -> mm (thieu = 0)."""
    rain = rain or {}
    return {d: plan_day(zones, d, start, rain.get(d, 0.0), skip_mm, max_minutes) for d in range(7)}


def total_minutes(zones, rain=None, skip_mm=None, max_minutes=None):
    """Tong so phut tuoi trong tuan."""
    wk = plan_week(zones, "05:00", rain, skip_mm, max_minutes)
    return sum(end_minus_start(p) for plan in wk.values() for p in plan)


def minutes_saved(zones, rain, skip_mm, max_minutes=None):
    """So phut tuoi tiet kiem duoc so voi lich goc (khong mua, khong ngan sach)."""
    return total_minutes(zones) - total_minutes(zones, rain, skip_mm, max_minutes)


def end_minus_start(entry):
    return to_minutes(entry[2]) - to_minutes(entry[1])


def format_plan(plan):
    """Moi dong '<bat_dau>-<ket_thuc> <zone> (<n> min)'."""
    return ["%s-%s %s (%d min)" % (s, e, n, end_minus_start((n, s, e))) for n, s, e in plan]
