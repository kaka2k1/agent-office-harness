import pytest

from route_sim import BREAK_AFTER_MIN, BREAK_MIN, fmt_time, format_route, parse_hhmm, simulate, summary


def S(sid, op, cl, svc):
    return {"id": sid, "open": op, "close": cl, "service_min": svc}


def test_parse_hhmm():
    assert parse_hhmm("00:00") == 0
    assert parse_hhmm("08:45") == 525
    assert parse_hhmm("23:59") == 1439
    for bad in ["9:05", "24:00", "12:60", "ab:cd", "0905", "09:5", "", "09:05:00"]:
        with pytest.raises(ValueError):
            parse_hhmm(bad)


def test_fmt_time():
    assert fmt_time(0) == "00:00"
    assert fmt_time(90) == "01:30"
    assert fmt_time(1439) == "23:59"
    assert fmt_time(1440) == "00:00+1"
    assert fmt_time(1500) == "01:00+1"
    assert fmt_time(2900) == "00:20+2"


def test_constants():
    assert BREAK_AFTER_MIN == 270 and BREAK_MIN == 30


def test_wait_and_depart_include_waiting():
    r = simulate("08:00", [S("A", "09:00", "11:00", 15), S("B", "09:30", "10:30", 20)], [45, 20], return_travel=30)
    a, b = r["stops"]
    assert (a["arrive"], a["start"], a["depart"], a["wait"], a["late"]) == (525, 540, 555, 15, 0)
    assert (b["arrive"], b["start"], b["depart"], b["wait"], b["late"]) == (575, 575, 595, 0, 0)
    assert r["finish"] == 625 and r["return_break"] is False
    assert a["break_before"] is False and b["break_before"] is False


def test_late_is_by_arrival_only():
    stops = [S("C", "08:00", "09:00", 30), S("D", "08:00", "09:30", 5)]
    r = simulate("08:00", stops, [60, 31])
    c, d = r["stops"]
    assert c["arrive"] == 540 and c["late"] == 0 and c["depart"] == 570      # on time at the closing minute
    assert d["arrive"] == 601 and d["late"] == 31 and d["depart"] == 606     # late but still served
    assert r["finish"] == 606


def test_breaks_strictly_over_limit():
    stops = [S(str(i), "00:00", "23:59", 10) for i in range(4)]
    r = simulate("06:00", stops, [200, 70, 100, 50], return_travel=150)
    flags = [s["break_before"] for s in r["stops"]]
    assert flags == [False, False, True, False]       # 200+70 == 270 is not over; 270+100 is
    assert [s["arrive"] for s in r["stops"]] == [560, 640, 780, 840]
    assert [s["depart"] for s in r["stops"]] == [570, 650, 790, 850]
    assert r["return_break"] is True                   # driving 150 + 150 > 270
    assert r["finish"] == 850 + 30 + 150


def test_break_resets_counter_and_second_break():
    stops = [S("a", "00:00", "23:59", 0), S("b", "00:00", "23:59", 0), S("c", "00:00", "23:59", 0), S("d", "00:00", "23:59", 0)]
    r = simulate("05:00", stops, [250, 30, 240, 40])
    assert [s["break_before"] for s in r["stops"]] == [False, True, False, True]
    assert [s["arrive"] for s in r["stops"]] == [550, 610, 850, 920]


def test_long_first_leg_and_waiting_not_driving():
    r = simulate("05:00", [S("a", "00:00", "23:59", 0)], [300])
    assert r["stops"][0]["break_before"] is False and r["stops"][0]["arrive"] == 600
    # waiting 2 h at the first stop and serving 60 minutes do not count as driving
    stops = [S("a", "10:00", "12:00", 60), S("b", "00:00", "23:59", 0)]
    r = simulate("06:00", stops, [200, 70])
    assert r["stops"][0]["wait"] == 40 and r["stops"][0]["start"] == 600
    assert r["stops"][1]["break_before"] is False
    assert r["stops"][1]["arrive"] == 600 + 60 + 70


def test_past_midnight_and_zero_length_window():
    r = simulate("22:00", [S("a", "23:00", "23:00", 30)], [60], return_travel=120)
    a = r["stops"][0]
    assert a["arrive"] == 1380 and a["late"] == 0 and a["depart"] == 1410
    assert r["finish"] == 1530
    assert fmt_time(r["finish"]) == "01:30+1"


def test_validation():
    ok = [S("a", "08:00", "09:00", 5)]
    with pytest.raises(ValueError):
        simulate("08:00", ok, [])
    with pytest.raises(ValueError):
        simulate("08:00", [S("a", "10:00", "09:00", 5)], [5])
    with pytest.raises(ValueError):
        simulate("08:00", [S("a", "08:00", "09:00", -1)], [5])
    with pytest.raises(ValueError):
        simulate("08:00", ok, [-5])
    with pytest.raises(ValueError):
        simulate("8:00", ok, [5])
    assert simulate("08:00", [], []) == {"stops": [], "finish": 480, "return_break": False}


def test_summary():
    r = simulate("08:00", [S("A", "09:00", "11:00", 15), S("B", "09:30", "10:30", 20)], [45, 20], return_travel=30)
    assert summary(r) == {"late_stops": [], "on_time": 2, "total_wait": 15, "total_late": 0, "finish": 625, "feasible": True}
    stops = [S("C", "08:00", "09:00", 30), S("D", "08:00", "09:30", 5), S("E", "12:00", "13:00", 5)]
    r = simulate("08:00", stops, [60, 31, 10])
    s = summary(r)
    assert s["late_stops"] == ["D"] and s["on_time"] == 2 and s["total_late"] == 31
    assert s["total_wait"] == 12 * 60 - 616 and s["feasible"] is False


def test_format_route():
    r = simulate("08:00", [S("A", "09:00", "11:00", 15), S("B", "09:30", "10:30", 20)], [45, 20], return_travel=30)
    assert format_route(r) == [
        "A: arrive 08:45 start 09:00 depart 09:15 wait 15",
        "B: arrive 09:35 start 09:35 depart 09:55",
        "finish 10:25",
    ]
    stops = [S("x", "00:00", "23:59", 10), S("y", "00:00", "07:00", 10)]
    r = simulate("05:00", stops, [200, 100])
    assert format_route(r) == [
        "x: arrive 08:20 start 08:20 depart 08:30",
        "y: arrive 10:40 start 10:40 depart 10:50 late 220 break",
        "finish 10:50",
    ]
