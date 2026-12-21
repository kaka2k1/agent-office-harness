import pytest

from eta import plan


def S(id, km, service=0, window=None):
    d = {"id": id, "dist_km": km, "service_min": service}
    if window is not None:
        d["window"] = window
    return d


def test_simple_route_no_windows():
    r = plan([S("a", 30, 10), S("b", 60, 5)], 480, 60)
    a, b = r["stops"]
    assert (a["arrive"], a["start"], a["depart"]) == (510, 510, 520)
    assert (b["arrive"], b["start"], b["depart"]) == (580, 580, 585)
    assert r["end"] == 585
    assert r["total_wait"] == r["total_late"] == r["total_break"] == 0


def test_missing_service_and_window_keys():
    r = plan([{"id": "x", "dist_km": 15}], 0, 30)
    assert r["stops"][0] == {"id": "x", "arrive": 30, "wait": 0, "start": 30, "depart": 30,
                             "late_min": 0, "break_min": 0}


def test_arrival_rounded_up():
    r = plan([S("a", 10, 0)], 0, 40)           # 15 min exactly
    assert r["stops"][0]["arrive"] == 15
    r = plan([S("a", 10, 0)], 0, 35)  # 17.142857 -> 18
    assert r["stops"][0]["arrive"] == 18


def test_early_arrival_waits_until_opening():
    r = plan([S("a", 30, 10, (600, 700))], 480, 60)       # arrives 510, opens 600
    a = r["stops"][0]
    assert (a["arrive"], a["wait"], a["start"], a["depart"], a["late_min"]) == (510, 90, 600, 610, 0)
    assert r["end"] == 610 and r["total_wait"] == 90


def test_wait_pushes_following_stops():
    r = plan([S("a", 30, 10, (600, 700)), S("b", 30, 0)], 480, 60)
    assert r["stops"][1]["arrive"] == 640
    assert r["end"] == 640


def test_late_measured_at_service_start_not_departure():
    r = plan([S("a", 60, 30, (400, 540))], 480, 60)      # arrives 540 = closing time
    a = r["stops"][0]
    assert a["arrive"] == 540 and a["start"] == 540
    assert a["late_min"] == 0 and a["depart"] == 570
    r = plan([S("a", 70, 30, (400, 540))], 480, 60)      # arrives 550
    assert r["stops"][0]["late_min"] == 10 and r["total_late"] == 10


def test_late_stop_is_still_served_and_late_does_not_wait():
    r = plan([S("a", 120, 5, (0, 60))], 0, 60)
    a = r["stops"][0]
    assert (a["arrive"], a["wait"], a["start"], a["late_min"], a["depart"]) == (120, 0, 120, 60, 125)


def test_break_inserted_when_limit_exceeded():
    r = plan([S("a", 300, 0)], 0, 60, limit_min=270, break_min=45)
    a = r["stops"][0]
    assert a["break_min"] == 45
    assert a["arrive"] == 345 and r["total_break"] == 45


def test_no_break_when_exactly_at_limit():
    r = plan([S("a", 270, 0), S("b", 1, 0)], 0, 60)
    a, b = r["stops"]
    assert a["arrive"] == 270 and a["break_min"] == 0
    assert b["break_min"] == 45 and b["arrive"] == 316


def test_driving_counter_accumulates_across_stops_and_ignores_service():
    stops = [S("a", 100, 60), S("b", 100, 60), S("c", 100, 0)]
    r = plan(stops, 0, 60)
    a, b, c = r["stops"]
    assert a["break_min"] == 0 and b["break_min"] == 0
    # third leg: already driven 200, leg is 100 -> 30 min until the 270 limit, break 45, 70 more
    assert c["break_min"] == 45
    assert b["depart"] == 100 + 60 + 100 + 60
    assert c["arrive"] == b["depart"] + 30 + 45 + 70


def test_break_resets_counter_to_the_remainder():
    r = plan([S("a", 300, 0), S("b", 240, 0), S("c", 61, 0)], 0, 60)
    a, b, c = r["stops"]
    assert a["break_min"] == 45           # drove 270, break, then 30 more -> counter 30
    assert b["break_min"] == 0            # 30 + 240 = 270 exactly -> no break
    assert c["break_min"] == 45           # 270 + 61 > 270


def test_very_long_leg_needs_two_breaks():
    r = plan([S("a", 600, 0)], 0, 60)
    a = r["stops"][0]
    assert a["break_min"] == 90 and a["arrive"] == 690


def test_validation_and_empty():
    assert plan([], 123, 50) == {"stops": [], "end": 123, "total_wait": 0, "total_late": 0, "total_break": 0}
    with pytest.raises(ValueError):
        plan([S("a", 1)], 0, 0)
    with pytest.raises(ValueError):
        plan([S("a", -1)], 0, 50)
    with pytest.raises(ValueError):
        plan([S("a", 1, 0, (100, 50))], 0, 50)
