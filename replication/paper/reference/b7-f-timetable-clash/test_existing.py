import pytest

import timetable as m


def s(i, day, a, b):
    return {"id": i, "day": day, "start": a, "end": b}


def test_time_helpers():
    assert m.to_min("08:30") == 510 and m.to_hhmm(510) == "08:30" and m.to_hhmm(0) == "00:00"
    for bad in ("8:30", "24:00", "12:60", "ab:cd", None):
        with pytest.raises(ValueError):
            m.to_min(bad)


def test_overlaps_and_conflicts():
    a, b, c = s("a", "Mon", "08:00", "09:30"), s("b", "Mon", "09:30", "10:00"), s("c", "Mon", "09:00", "09:45")
    assert not m.overlaps(a, b) and m.overlaps(a, c) and m.overlaps(b, c)
    assert not m.overlaps(a, s("d", "Tue", "08:00", "09:30"))
    assert m.conflicts([c, b, a]) == [("a", "c"), ("b", "c")]
    assert m.can_add([a, b], s("e", "Mon", "10:00", "11:00")) and not m.can_add([a, b], c)
    with pytest.raises(ValueError):
        m.overlaps(a, s("x", "Mon", "10:00", "10:00"))
    with pytest.raises(ValueError):
        m.overlaps(a, s("x", "Funday", "10:00", "11:00"))


def test_free_slots_and_load():
    ss = [s("a", "Mon", "08:00", "09:30"), s("b", "Mon", "09:00", "11:00"), s("c", "Mon", "13:00", "14:00"),
          s("d", "Tue", "10:00", "12:00")]
    assert m.free_slots(ss, "Mon") == [("11:00", "13:00"), ("14:00", "18:00")]
    assert m.free_slots(ss, "Wed") == [("08:00", "18:00")]
    assert m.free_slots(ss, "Mon", "09:30", "13:30") == [("11:00", "13:00")]
    assert m.day_load(ss) == {"Mon": 240, "Tue": 120}
