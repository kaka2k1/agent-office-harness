import pytest

from dilution import (dilute_volume, serial_plan, stock_needed, tube_prep, steps_to_reach,
                      mix_two, ppm_to_molar, molar_to_ppm)


def test_dilute_volume_basic():
    assert dilute_volume(10.0, 2.0, 50.0) == (10.0, 40.0)
    assert dilute_volume(1.0, 0.1, 25.0) == (2.5, 22.5)
    assert dilute_volume(3, 1, 10) == (3.333333, 6.666667)


def test_dilute_volume_equal_concentration_allowed():
    assert dilute_volume(5.0, 5.0, 20.0) == (20.0, 0.0)


@pytest.mark.parametrize("args", [(1.0, 2.0, 10.0), (0, 1, 1), (1, 0, 1), (1, 1, 0), (-1, 1, 1)])
def test_dilute_volume_errors(args):
    with pytest.raises(ValueError):
        dilute_volume(*args)


def test_serial_plan_ten_fold():
    plan = serial_plan(1000.0, 10, 3, 9.0)
    assert [set(r) for r in plan] == [{"step", "conc", "transfer", "diluent"}] * 3
    assert [r["step"] for r in plan] == [1, 2, 3]
    assert [r["conc"] for r in plan] == [100.0, 10.0, 1.0]
    assert all(r["transfer"] == 0.9 for r in plan)
    assert all(r["diluent"] == 8.1 for r in plan)


def test_serial_plan_factor_two_and_float_factor():
    plan = serial_plan(64.0, 2, 4, 1.0)
    assert [r["conc"] for r in plan] == [32.0, 16.0, 8.0, 4.0]
    assert plan[0]["transfer"] == 0.5 and plan[0]["diluent"] == 0.5
    plan = serial_plan(1.0, 3, 2, 3.0)
    assert [r["conc"] for r in plan] == [0.333333, 0.111111]
    assert plan[1]["transfer"] == 1.0 and plan[1]["diluent"] == 2.0


@pytest.mark.parametrize("args", [(1, 1, 3, 1), (1, 0.5, 3, 1), (1, 2, 0, 1), (0, 2, 3, 1), (1, 2, 3, 0), (1, 2, 1.5, 1)])
def test_serial_plan_errors(args):
    with pytest.raises(ValueError):
        serial_plan(*args)


def test_stock_needed_and_tube_prep():
    plan = serial_plan(1000.0, 10, 3, 9.0)
    assert stock_needed(plan) == 0.9
    assert tube_prep(plan) == [9.9, 9.9, 9.0]
    single = serial_plan(10.0, 4, 1, 8.0)
    assert stock_needed(single) == 2.0
    assert tube_prep(single) == [8.0]
    with pytest.raises(ValueError):
        stock_needed([])


@pytest.mark.parametrize("c0,target,factor,expected", [
    (125, 1, 5, 3),
    (1000, 1, 10, 3),
    (1000, 2, 10, 3),
    (1000, 10, 10, 2),
    (1000, 1000, 10, 0),
    (500, 1000, 10, 0),
    (1, 0.001, 10, 3),
    (343, 1, 7, 3),
    (343, 2, 7, 3),
    (343, 1.5, 7, 3),
    (344, 1, 7, 4),
    (100, 1, 2, 7),
    (81, 1, 3, 4),
])
def test_steps_to_reach(c0, target, factor, expected):
    assert steps_to_reach(c0, target, factor) == expected


def test_steps_to_reach_errors():
    for args in ((10, 1, 1), (10, 1, 0.5), (0, 1, 2), (10, 0, 2)):
        with pytest.raises(ValueError):
            steps_to_reach(*args)


def test_mix_two():
    assert mix_two(10, 1, 0, 3) == 2.5
    assert mix_two(10, 3, 2, 1) == 8.0
    assert mix_two(4, 0, 9, 2) == 9.0
    assert mix_two(1, 1, 3, 1) == 2.0
    assert mix_two(0, 1, 0, 1) == 0.0
    with pytest.raises(ValueError):
        mix_two(1, 0, 1, 0)
    with pytest.raises(ValueError):
        mix_two(-1, 1, 1, 1)


def test_ppm_conversions():
    assert ppm_to_molar(58.44, 58.44) == 0.001
    assert ppm_to_molar(1000, 40.0) == 0.025
    assert ppm_to_molar(0, 10) == 0.0
    assert molar_to_ppm(0.001, 58.44) == 58.44
    assert molar_to_ppm(0.025, 40.0) == 1000.0
    assert ppm_to_molar(1, 180.156) == 5.551e-06
    with pytest.raises(ValueError):
        ppm_to_molar(10, 0)
    with pytest.raises(ValueError):
        molar_to_ppm(-1, 10)
    with pytest.raises(ValueError):
        molar_to_ppm(1, -10)
