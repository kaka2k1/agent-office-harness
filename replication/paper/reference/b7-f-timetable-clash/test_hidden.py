import pytest

import timetable as m


def s(i, day, a, b, building=None, weeks=None):
    d = {"id": i, "day": day, "start": a, "end": b}
    if building:
        d["building"] = building
    if weeks:
        d["weeks"] = weeks
    return d


def test_defaults_keep_old_behaviour():
    a, b = s("a", "Mon", "08:00", "09:30"), s("b", "Mon", "09:30", "10:00")
    assert not m.overlaps(a, b) and m.overlaps(a, s("c", "Mon", "09:00", "09:45"))
    assert m.conflicts([a, b, s("c", "Mon", "09:00", "09:45")]) == [("a", "c"), ("b", "c")]
    assert m.free_slots([a, b], "Mon") == [("10:00", "18:00")]
    assert m.day_load([a, b]) == {"Mon": 120}


def test_parity_weeks_never_clash():
    odd = s("o", "Mon", "09:00", "10:30", weeks="odd")
    even = s("e", "Mon", "09:30", "11:00", weeks="even")
    both = s("w", "Mon", "10:00", "10:15", weeks="all")
    assert not m.overlaps(odd, even) and not m.overlaps(even, odd)
    assert not m.overlaps(odd, even, travel=60)
    assert m.overlaps(odd, both) and m.overlaps(even, both) and m.overlaps(odd, s("o2", "Mon", "10:00", "11:00", weeks="odd"))
    assert m.conflicts([odd, even, both]) == [("e", "w"), ("o", "w")]
    assert m.can_add([odd], even) and not m.can_add([odd], both)
    with pytest.raises(ValueError):
        m.overlaps(odd, s("x", "Mon", "09:00", "10:00", weeks="weekly"))


def test_travel_between_different_buildings():
    a = s("a", "Mon", "08:00", "09:30", "A")
    b = s("b", "Mon", "09:30", "11:00", "B")
    assert not m.overlaps(a, b) and not m.overlaps(a, b, 0)
    assert m.overlaps(a, b, 10) and m.overlaps(b, a, travel=1)
    c = s("c", "Mon", "09:40", "10:30", "B")
    assert not m.overlaps(a, c, 10)            # gap is exactly the travel time
    assert m.overlaps(a, c, 11)
    assert m.overlaps(c, a, 11)                # symmetric
    assert not m.overlaps(a, s("d", "Tue", "09:30", "10:00", "B"), 120)


def test_same_or_unknown_building_needs_no_travel():
    a = s("a", "Mon", "08:00", "09:00", "A")
    assert not m.overlaps(a, s("b", "Mon", "09:00", "10:00", "A"), 30)
    assert not m.overlaps(a, s("c", "Mon", "09:00", "10:00"), 30)
    assert not m.overlaps(s("d", "Mon", "09:00", "10:00"), a, 30)
    assert not m.overlaps(s("e", "Mon", "09:00", "10:00"), s("f", "Mon", "08:00", "09:00"), 30)
    assert m.overlaps(a, s("g", "Mon", "08:30", "10:00", "A"), 0)


def test_conflicts_and_can_add_with_travel():
    ss = [s("a", "Mon", "08:00", "09:30", "A"), s("b", "Mon", "09:30", "11:00", "B"),
          s("c", "Mon", "11:15", "12:00", "A"), s("z", "Tue", "08:00", "09:00", "A")]
    assert m.conflicts(ss) == []
    assert m.conflicts(ss, 15) == [("a", "b")]
    assert m.conflicts(ss, travel=16) == [("a", "b"), ("b", "c")]
    assert m.can_add(ss, s("n", "Mon", "12:00", "13:00", "B"), 0)
    assert not m.can_add(ss, s("n", "Mon", "12:00", "13:00", "B"), 1)
    assert m.can_add(ss, s("n", "Mon", "12:10", "13:00", "B"), 10)
    assert m.can_add(ss, s("n", "Mon", "12:00", "13:00", "A"), 60)


def test_travel_validation():
    a = s("a", "Mon", "08:00", "09:00", "A")
    for fn in (lambda: m.overlaps(a, a, -1), lambda: m.conflicts([a], -5), lambda: m.can_add([a], a, travel=-1)):
        with pytest.raises(ValueError):
            fn()


SS = [s("M1", "Mon", "08:00", "09:30"), s("M2", "Mon", "09:30", "11:00"), s("M3", "Mon", "09:40", "10:40", weeks="odd"),
      s("M4", "Mon", "13:00", "14:00"), s("M5", "Mon", "15:00", "16:00", weeks="even"),
      s("T1", "Tue", "10:00", "12:00"), s("T2", "Tue", "11:00", "13:00", weeks="odd")]


def test_free_slots_week_filter():
    assert m.free_slots(SS, "Mon", week=1) == [("11:00", "13:00"), ("14:00", "18:00")]
    assert m.free_slots(SS, "Mon", week=2) == [("11:00", "13:00"), ("14:00", "15:00"), ("16:00", "18:00")]
    assert m.free_slots(SS, "Mon", week=None) == [("11:00", "13:00"), ("14:00", "15:00"), ("16:00", "18:00")]
    assert m.free_slots(SS, "Mon") == m.free_slots(SS, "Mon", week=None)
    assert m.free_slots(SS, "Tue", "08:00", "18:00", 3) == [("08:00", "10:00"), ("13:00", "18:00")]
    assert m.free_slots(SS, "Tue", "08:00", "18:00", 4) == [("08:00", "10:00"), ("12:00", "18:00")]
    assert m.free_slots(SS, "Tue", week=None) == [("08:00", "10:00"), ("13:00", "18:00")]


def test_free_slots_window_clipping_and_empty_days():
    assert m.free_slots(SS, "Wed", week=2) == [("08:00", "18:00")]
    assert m.free_slots(SS, "Mon", "09:00", "12:00", week=1) == [("11:00", "12:00")]
    assert m.free_slots(SS, "Mon", "08:00", "11:00", 1) == []
    assert m.free_slots([s("x", "Mon", "07:00", "08:30", weeks="even")], "Mon", week=2) == [("08:30", "18:00")]
    assert m.free_slots([s("x", "Mon", "07:00", "08:30", weeks="even")], "Mon", week=1) == [("08:00", "18:00")]


def test_day_load_week_filter():
    assert m.day_load(SS) == {"Mon": 300, "Tue": 180}
    assert m.day_load(SS, week=1) == {"Mon": 240, "Tue": 180}
    assert m.day_load(SS, week=2) == {"Mon": 300, "Tue": 120}
    assert m.day_load([s("o", "Fri", "08:00", "09:00", weeks="odd")], week=2) == {}
    assert m.day_load([], week=1) == {}


def test_week_argument_validation():
    for bad in (0, -1, 1.5):
        with pytest.raises(ValueError):
            m.day_load(SS, week=bad)
        with pytest.raises(ValueError):
            m.free_slots(SS, "Mon", week=bad)
