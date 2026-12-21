import math


def _valid_temp(t):
    return t is not None and -90 <= t <= 60


def daily_summary(readings):
    latest = {}
    for r in readings:
        latest[r["ts"]] = r
    days = {}
    for ts in latest:
        days.setdefault(ts[:10], []).append(latest[ts])
    out = {}
    for day, rows in days.items():
        temps = [r.get("temp_c") for r in rows if _valid_temp(r.get("temp_c"))]
        rain = [r.get("rain_mm") for r in rows
                if r.get("rain_mm") is not None and r.get("rain_mm") >= 0]
        out[day] = {
            "tmin": min(temps) if temps else None,
            "tmax": max(temps) if temps else None,
            "tmean": round(sum(temps) / len(temps), 2) if temps else None,
            "rain_total": round(sum(rain), 2) if rain else 0.0,
            "n": len(rows),
        }
    return out


def mean_wind_direction(speeds, dirs):
    if len(speeds) != len(dirs):
        raise ValueError("length mismatch")
    s_sum = c_sum = 0.0
    for sp, d in zip(speeds, dirs):
        if sp is None or d is None or sp <= 0:
            continue
        rad = math.radians(d)
        s_sum += sp * math.sin(rad)
        c_sum += sp * math.cos(rad)
    if math.hypot(s_sum, c_sum) < 1e-9:
        return None
    ang = round(math.degrees(math.atan2(s_sum, c_sum)) % 360.0, 1)
    if ang >= 360.0:
        ang = 0.0
    return ang


def wind_chill(temp_c, wind_kmh):
    if temp_c <= 10 and wind_kmh > 4.8:
        v = wind_kmh ** 0.16
        return round(13.12 + 0.6215 * temp_c - 11.37 * v + 0.3965 * temp_c * v, 1)
    return float(temp_c)


def degree_days(summary, base=18.0):
    hdd = cdd = 0.0
    for row in summary.values():
        t = row["tmean"]
        if t is None:
            continue
        hdd += max(0.0, base - t)
        cdd += max(0.0, t - base)
    return {"hdd": round(hdd, 2), "cdd": round(cdd, 2)}
