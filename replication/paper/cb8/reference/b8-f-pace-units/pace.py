"""Running pace / split calculator. Distances are in km, times in seconds."""
import math

KM_PER_UNIT = {"km": 1.0, "mi": 1.609344}


def _factor(unit):
    if unit not in KM_PER_UNIT:
        raise ValueError("unknown unit %r" % (unit,))
    return KM_PER_UNIT[unit]


def half_up(x):
    """Round to the nearest integer, exact halves go up."""
    return int(math.floor(x + 0.5))


def parse_time(text):
    """'1:05:30' or '25:10' -> seconds (int). Anything else -> ValueError."""
    parts = text.strip().split(":")
    if len(parts) not in (2, 3) or not all(p.isdigit() for p in parts):
        raise ValueError("bad time %r" % text)
    nums = [int(p) for p in parts]
    if nums[-1] >= 60 or (len(nums) == 3 and nums[1] >= 60):
        raise ValueError("bad time %r" % text)
    total = 0
    for n in nums:
        total = total * 60 + n
    return total


def fmt_duration(sec):
    """'m:ss' below one hour, 'h:mm:ss' from one hour up (seconds rounded half up)."""
    sec = half_up(sec)
    h, rest = divmod(sec, 3600)
    m, s = divmod(rest, 60)
    if h:
        return "%d:%02d:%02d" % (h, m, s)
    return "%d:%02d" % (m, s)


def fmt_pace(sec_per_unit, unit="km"):
    """Pace as 'm:ss/<unit>' (seconds rounded half up; minutes may exceed 59)."""
    _factor(unit)
    sec = half_up(sec_per_unit)
    return "%d:%02d/%s" % (sec // 60, sec % 60, unit)


def pace(distance_km, time_s, unit="km"):
    """Seconds per unit."""
    f = _factor(unit)
    if distance_km <= 0 or time_s < 0:
        raise ValueError("bad distance or time")
    return time_s / (distance_km / f)


def finish_time(distance_km, pace_s, unit="km"):
    """Finishing time in whole seconds for a constant pace (seconds per unit)."""
    f = _factor(unit)
    if distance_km < 0 or pace_s <= 0:
        raise ValueError("bad distance or pace")
    return half_up(pace_s * (distance_km / f))


def split_times(distance_km, pace_s, unit="km"):
    """[(mark_in_unit, elapsed_seconds)] for every full unit plus the final partial one."""
    f = _factor(unit)
    if distance_km <= 0 or pace_s <= 0:
        raise ValueError("bad distance or pace")
    d = distance_km / f
    full = int(math.floor(d + 1e-9))
    out = [(k, half_up(pace_s * k)) for k in range(1, full + 1)]
    if d - full >= 0.005:
        out.append((half_up(d * 100) / 100.0, half_up(pace_s * d)))
    return out


def race_table(distances, pace_s, unit="km"):
    """[(name, 'h:mm:ss')] sorted by distance (then name); distances: name -> km."""
    _factor(unit)
    rows = sorted(distances.items(), key=lambda kv: (kv[1], kv[0]))
    return [(name, fmt_duration(finish_time(km, pace_s, unit))) for name, km in rows]
