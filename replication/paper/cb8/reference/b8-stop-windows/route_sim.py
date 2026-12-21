"""Mo phong tuyen giao hang co khung gio (time window) va nghi bat buoc cua tai xe."""

BREAK_AFTER_MIN = 270
BREAK_MIN = 30


def parse_hhmm(text):
    parts = text.split(":")
    if len(parts) != 2 or not all(p.isdigit() for p in parts) or len(parts[0]) != 2 or len(parts[1]) != 2:
        raise ValueError("bad time " + repr(text))
    hour, minute = int(parts[0]), int(parts[1])
    if hour > 23 or minute > 59:
        raise ValueError("bad time " + repr(text))
    return hour * 60 + minute


def fmt_time(minutes):
    day, rest = divmod(minutes, 1440)
    text = "%02d:%02d" % divmod(rest, 60)
    return text + ("+%d" % day if day else "")


def _drive(t, driving, leg):
    """Lai xe mot chang; nghi 30 phut truoc chang neu da lai >0 va tong se vuot 270 phut."""
    took = False
    if driving > 0 and driving + leg > BREAK_AFTER_MIN:
        t += BREAK_MIN
        driving = 0
        took = True
    return t + leg, driving + leg, took


def simulate(start, stops, travel, return_travel=0):
    if len(travel) != len(stops):
        raise ValueError("travel must have one entry per stop")
    t = parse_hhmm(start)
    driving = 0
    out = []
    for stop, leg in zip(stops, travel):
        opens = parse_hhmm(stop["open"])
        closes = parse_hhmm(stop["close"])
        if opens > closes or stop["service_min"] < 0 or leg < 0:
            raise ValueError("bad stop " + str(stop["id"]))
        t, driving, took = _drive(t, driving, leg)
        arrive = t
        begin = max(arrive, opens)
        depart = begin + stop["service_min"]
        out.append({"id": stop["id"], "arrive": arrive, "start": begin, "depart": depart,
                    "wait": begin - arrive, "late": max(0, arrive - closes), "break_before": took})
        t = depart
    t, driving, took = _drive(t, driving, return_travel)
    return {"stops": out, "finish": t, "return_break": took}


def summary(result):
    late = [s for s in result["stops"] if s["late"] > 0]
    return {
        "late_stops": [s["id"] for s in late],
        "on_time": len(result["stops"]) - len(late),
        "total_wait": sum(s["wait"] for s in result["stops"]),
        "total_late": sum(s["late"] for s in result["stops"]),
        "finish": result["finish"],
        "feasible": not late,
    }


def format_route(result):
    lines = []
    for s in result["stops"]:
        line = "%s: arrive %s start %s depart %s" % (s["id"], fmt_time(s["arrive"]), fmt_time(s["start"]),
                                                    fmt_time(s["depart"]))
        if s["wait"]:
            line += " wait %d" % s["wait"]
        if s["late"]:
            line += " late %d" % s["late"]
        if s["break_before"]:
            line += " break"
        lines.append(line)
    lines.append("finish " + fmt_time(result["finish"]))
    return lines
