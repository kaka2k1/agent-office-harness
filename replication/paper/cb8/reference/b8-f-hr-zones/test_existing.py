import pytest

import hrzones as m

SAMPLES = [(600, 100), (600, 120), (300, 150), (60, 190)]


def test_estimate_max_hr():
    assert m.estimate_max_hr(30) == 190
    assert m.estimate_max_hr(10) == 210
    for bad in (9, 101):
        with pytest.raises(ValueError):
            m.estimate_max_hr(bad)


def test_zone_bounds_exact_and_rounded():
    assert m.zone_bounds(190) == [(95, 114), (114, 133), (133, 152), (152, 171), (171, 190)]
    assert m.zone_bounds(185) == [(93, 111), (111, 130), (130, 148), (148, 167), (167, 185)]
    with pytest.raises(ValueError):
        m.zone_bounds(0)


def test_zone_of():
    assert [m.zone_of(h, 190) for h in (0, 94, 95, 113, 114, 151, 152, 170, 171, 189, 190, 230)] == \
        [0, 0, 1, 1, 2, 3, 4, 4, 5, 5, 5, 5]
    with pytest.raises(ValueError):
        m.zone_of(-1, 190)


def test_time_and_load():
    t = m.time_in_zones(SAMPLES, 185)
    assert t == {0: 0, 1: 600, 2: 600, 3: 0, 4: 300, 5: 60}
    assert m.time_in_zones([], 185) == {z: 0 for z in range(6)}
    assert m.training_load(SAMPLES, 185) == 55.0


def test_report():
    assert m.zone_report(SAMPLES, 185) == [
        "Z0 0:00 0%", "Z1 10:00 38%", "Z2 10:00 38%", "Z3 0:00 0%", "Z4 5:00 19%", "Z5 1:00 3%", "Load 55.0"]
    assert m.zone_report([], 185)[0] == "Z0 0:00 0%"
