import pytest

import hrzones as m

SAMPLES = [(600, 100), (600, 120), (300, 150), (60, 190)]


def test_defaults_are_unchanged():
    assert m.estimate_max_hr(30) == 190
    assert m.estimate_max_hr(30, "classic") == 190
    assert m.zone_bounds(185) == [(93, 111), (111, 130), (130, 148), (148, 167), (167, 185)]
    assert m.zone_of(148, 185) == 4
    assert m.zone_of(148, 185, None) == 4
    assert m.training_load(SAMPLES, 185) == 55.0
    assert m.zone_report(SAMPLES, 185)[-1] == "Load 55.0"


def test_tanaka_formula_rounds_half_up():
    assert m.estimate_max_hr(40, "tanaka") == 180
    assert m.estimate_max_hr(30, formula="tanaka") == 187
    assert m.estimate_max_hr(45, "tanaka") == 177       # 176.5
    assert m.estimate_max_hr(25, "tanaka") == 191       # 190.5
    assert m.estimate_max_hr(10, "tanaka") == 201
    assert m.estimate_max_hr(100, "tanaka") == 138


def test_formula_and_age_validation():
    with pytest.raises(ValueError):
        m.estimate_max_hr(30, "fox")
    with pytest.raises(ValueError):
        m.estimate_max_hr(30, "Tanaka")
    for f in ("classic", "tanaka"):
        for age in (9, 101):
            with pytest.raises(ValueError):
                m.estimate_max_hr(age, f)


def test_karvonen_zone_bounds_round_half_up():
    # max 185, rest 60, reserve 125: 62.5, 75, 87.5, 100, 112.5, 125 added to 60
    assert m.zone_bounds(185, 60) == [(123, 135), (135, 148), (148, 160), (160, 173), (173, 185)]
    assert m.zone_bounds(max_hr=185, rest_hr=60) == m.zone_bounds(185, 60)
    # max 190, rest 50: reserve 140 -> every edge is exact
    assert m.zone_bounds(190, 50) == [(120, 134), (134, 148), (148, 162), (162, 176), (176, 190)]


def test_karvonen_last_edge_is_max_hr_and_first_is_above_rest():
    for max_hr, rest in ((185, 60), (171, 47), (200, 33)):
        b = m.zone_bounds(max_hr, rest)
        assert b[-1][1] == max_hr
        assert b[0][0] > rest
        assert all(b[i][1] == b[i + 1][0] for i in range(4))


def test_zone_of_with_rest_hr_edges():
    z = lambda hr: m.zone_of(hr, 185, 60)
    assert [z(h) for h in (0, 122, 123, 134, 135, 147, 148, 159, 160, 172, 173, 185, 210)] == \
        [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 5]
    assert m.zone_of(123, 185, rest_hr=60) == 1
    # the same heart rate is a different zone without the resting rate
    assert m.zone_of(150, 185) == 4 and m.zone_of(150, 185, 60) == 3


def test_time_in_zones_and_load_with_rest_hr():
    t = m.time_in_zones(SAMPLES, 185, 60)
    assert t == {0: 1200, 1: 0, 2: 0, 3: 300, 4: 0, 5: 60}
    assert m.training_load(SAMPLES, 185, 60) == pytest.approx(20.0)
    assert m.training_load(SAMPLES, 185, rest_hr=60) == pytest.approx(20.0)
    assert m.time_in_zones([], 185, 60) == {z: 0 for z in range(6)}


def test_report_with_rest_hr():
    assert m.zone_report(SAMPLES, 185, 60) == [
        "Z0 20:00 76%", "Z1 0:00 0%", "Z2 0:00 0%", "Z3 5:00 19%", "Z4 0:00 0%", "Z5 1:00 3%", "Load 20.0"]
    assert m.zone_report([], 185, 60) == [
        "Z0 0:00 0%", "Z1 0:00 0%", "Z2 0:00 0%", "Z3 0:00 0%", "Z4 0:00 0%", "Z5 0:00 0%", "Load 0.0"]


def test_max_and_above_stay_in_zone_five_and_below_zone_one_is_zero():
    assert m.zone_of(185, 185, 60) == 5
    assert m.zone_of(250, 185, 60) == 5
    assert m.zone_of(60, 185, 60) == 0          # resting heart rate itself is below zone 1
    assert m.zone_of(0, 185, 60) == 0


def test_rest_hr_validation():
    for bad in (0, -5, 185, 200):
        with pytest.raises(ValueError):
            m.zone_bounds(185, bad)
        with pytest.raises(ValueError):
            m.zone_of(100, 185, bad)
        with pytest.raises(ValueError):
            m.time_in_zones([], 185, bad)
        with pytest.raises(ValueError):
            m.training_load([], 185, bad)
        with pytest.raises(ValueError):
            m.zone_report([], 185, bad)
    with pytest.raises(ValueError):
        m.zone_bounds(0, None)
    with pytest.raises(ValueError):
        m.zone_of(-1, 185, 60)
    with pytest.raises(ValueError):
        m.time_in_zones([(-5, 100)], 185, 60)
