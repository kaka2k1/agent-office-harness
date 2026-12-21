import math


def plan(stops, depart_min, speed_kmh, limit_min=270, break_min=45):
    if speed_kmh <= 0:
        raise ValueError("speed must be positive")
    clock = depart_min
    driving = 0.0
    rows = []
    tot_wait = tot_late = tot_break = 0
    for s in stops:
        if s["dist_km"] < 0:
            raise ValueError("negative distance")
        w = s.get("window")
        if w is not None and w[0] > w[1]:
            raise ValueError("bad window")
        t = s["dist_km"] / speed_kmh * 60.0
        taken = 0
        while driving + t > limit_min + 1e-9:
            used = limit_min - driving
            clock += used + break_min
            t -= used
            taken += break_min
            driving = 0.0
        driving += t
        clock += t
        arrive = math.ceil(round(clock, 6))
        start = arrive
        wait = 0
        if w is not None and arrive < w[0]:
            wait = w[0] - arrive
            start = w[0]
        late = max(0, start - w[1]) if w is not None else 0
        depart = start + s.get("service_min", 0)
        clock = depart
        rows.append({"id": s["id"], "arrive": arrive, "wait": wait, "start": start,
                     "depart": depart, "late_min": late, "break_min": taken})
        tot_wait += wait
        tot_late += late
        tot_break += taken
    return {"stops": rows, "end": clock, "total_wait": tot_wait,
            "total_late": tot_late, "total_break": tot_break}
