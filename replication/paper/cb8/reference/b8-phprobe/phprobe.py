BUFFERS = {
    4: [(0, 4.00), (10, 4.00), (20, 4.00), (25, 4.01), (30, 4.01), (40, 4.03), (50, 4.06)],
    7: [(0, 7.12), (10, 7.06), (20, 7.02), (25, 7.00), (30, 6.99), (40, 6.97), (50, 6.97)],
    10: [(0, 10.32), (10, 10.18), (20, 10.06), (25, 10.01), (30, 9.97), (40, 9.89), (50, 9.82)],
}


def nernst_slope(temp_c):
    return 0.19841 * (temp_c + 273.15)


def buffer_ph(nominal, temp_c):
    if nominal not in BUFFERS:
        raise ValueError("unknown buffer %r" % (nominal,))
    if not 0 <= temp_c <= 50:
        raise ValueError("temperature out of range")
    table = BUFFERS[nominal]
    for (t0, p0), (t1, p1) in zip(table, table[1:]):
        if t0 <= temp_c <= t1:
            frac = (temp_c - t0) / (t1 - t0)
            return round(p0 + (p1 - p0) * frac, 4)
    raise ValueError("temperature out of range")


def calibration_status(efficiency_pct, offset_mv):
    if 95 <= efficiency_pct <= 105:
        level = 2
    elif 90 <= efficiency_pct < 95:
        level = 1
    else:
        level = 0
    if abs(offset_mv) > 30:
        level = max(0, level - 1)
    return ("fail", "marginal", "ok")[level]


def calibrate_two(point1, point2, temp_c):
    (ph1, mv1), (ph2, mv2) = point1, point2
    if ph1 == ph2:
        raise ValueError("buffers must differ")
    slope = (mv2 - mv1) / (ph2 - ph1)
    offset = mv1 - slope * (ph1 - 7)
    eff = abs(slope) / nernst_slope(temp_c) * 100.0
    return {
        "slope": round(slope, 4),
        "offset_mv": round(offset, 4),
        "efficiency_pct": round(eff, 4),
        "temp_c": temp_c,
        "status": calibration_status(eff, offset),
    }


def ph_from_mv(mv, cal, temp_c):
    slope_t = cal["slope"] * (temp_c + 273.15) / (cal["temp_c"] + 273.15)
    return round(7 + (mv - cal["offset_mv"]) / slope_t, 3)
