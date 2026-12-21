"""Heart-rate training zones (beats per minute, durations in seconds)."""

ZONE_PCT = [50, 60, 70, 80, 90, 100]   # lower edge of zones 1..5 and the top of zone 5, % of max HR


def half_up_div(n, d):
    """n / d rounded to the nearest integer, exact halves up (n >= 0, d > 0)."""
    return (2 * n + d) // (2 * d)


def estimate_max_hr(age, formula="classic"):
    """classic: 220 - age; tanaka: 208 - 0.7 * age rounded half up; age must be 10..100."""
    if age < 10 or age > 100:
        raise ValueError("age out of range")
    if formula == "classic":
        return 220 - age
    if formula == "tanaka":
        return half_up_div(2080 - 7 * age, 10)
    raise ValueError("unknown formula %r" % (formula,))


def _check(max_hr, rest_hr):
    if max_hr <= 0:
        raise ValueError("max_hr must be > 0")
    if rest_hr is not None and not 0 < rest_hr < max_hr:
        raise ValueError("rest_hr must be between 0 and max_hr")


def zone_bounds(max_hr, rest_hr=None):
    """[(low, high)] for zones 1..5.

    Without rest_hr each edge is max_hr * pct / 100; with rest_hr (Karvonen) it is
    rest_hr + (max_hr - rest_hr) * pct / 100; always rounded half up.
    """
    _check(max_hr, rest_hr)
    rest = rest_hr or 0
    edges = [rest + half_up_div((max_hr - rest) * p, 100) for p in ZONE_PCT]
    return [(edges[i], edges[i + 1]) for i in range(5)]


def zone_of(hr, max_hr, rest_hr=None):
    """0 below zone 1, 1..4 inside the zones, 5 from the start of zone 5 upwards
    (the maximum itself and anything above it count as zone 5)."""
    if hr < 0:
        raise ValueError("negative heart rate")
    bounds = zone_bounds(max_hr, rest_hr)
    if hr < bounds[0][0]:
        return 0
    for z, (low, high) in enumerate(bounds, start=1):
        if z == 5 or hr < high:
            return z
    return 5


def time_in_zones(samples, max_hr, rest_hr=None):
    """samples: [(seconds, hr)] -> {0: s, 1: s, ..., 5: s} (all six keys always present)."""
    _check(max_hr, rest_hr)
    out = {z: 0 for z in range(6)}
    for seconds, hr in samples:
        if seconds < 0:
            raise ValueError("negative duration")
        out[zone_of(hr, max_hr, rest_hr)] += seconds
    return out


def training_load(samples, max_hr, rest_hr=None):
    """Sum of seconds * zone number, in minutes (float)."""
    t = time_in_zones(samples, max_hr, rest_hr)
    return sum(sec * z for z, sec in t.items()) / 60.0


def zone_report(samples, max_hr, rest_hr=None):
    """'Z0 0:00 0%' ... 'Z5 1:00 3%' and 'Load 55.0'; percent = floor of the share of total time."""
    t = time_in_zones(samples, max_hr, rest_hr)
    total = sum(t.values())
    lines = []
    for z in range(6):
        sec = t[z]
        pct = sec * 100 // total if total else 0
        lines.append("Z%d %d:%02d %d%%" % (z, sec // 60, sec % 60, pct))
    lines.append("Load %.1f" % training_load(samples, max_hr, rest_hr))
    return lines
