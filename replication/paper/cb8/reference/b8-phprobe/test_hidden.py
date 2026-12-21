import pytest

from phprobe import nernst_slope, buffer_ph, calibrate_two, calibration_status, ph_from_mv


def test_nernst_slope():
    assert nernst_slope(25) == pytest.approx(59.16, abs=0.01)
    assert nernst_slope(0) == pytest.approx(0.19841 * 273.15)
    assert nernst_slope(50) == pytest.approx(64.12, abs=0.01)


@pytest.mark.parametrize("nominal,t,expected", [
    (4, 25, 4.01),
    (7, 25, 7.0),
    (10, 25, 10.01),
    (7, 15, 7.04),
    (10, 22.5, 10.035),
    (4, 35, 4.02),
    (10, 50, 9.82),
    (7, 0, 7.12),
    (10, 0, 10.32),
    (7, 45, 6.97),
    (10, 5, 10.25),
])
def test_buffer_ph(nominal, t, expected):
    assert buffer_ph(nominal, t) == pytest.approx(expected, abs=1e-4)


def test_buffer_errors():
    for nominal, t in ((5, 25), (7, -0.1), (7, 50.1), ("7", 25)):
        with pytest.raises(ValueError):
            buffer_ph(nominal, t)


def test_calibrate_ideal_probe():
    cal = calibrate_two((7.0, 0.0), (4.0, 177.48), 25)
    assert set(cal) == {"slope", "offset_mv", "efficiency_pct", "temp_c", "status"}
    assert cal["slope"] == pytest.approx(-59.16, abs=1e-4)
    assert cal["offset_mv"] == pytest.approx(0.0, abs=1e-4)
    assert cal["efficiency_pct"] == pytest.approx(100.0, abs=0.01)
    assert cal["temp_c"] == 25
    assert cal["status"] == "ok"


def test_calibrate_order_independent_and_positive_efficiency():
    a = calibrate_two((4.01, 170.0), (10.01, -180.0), 25)
    b = calibrate_two((10.01, -180.0), (4.01, 170.0), 25)
    assert a == b
    assert a["slope"] == pytest.approx(-58.3333, abs=1e-4)
    assert a["efficiency_pct"] > 0
    assert a["efficiency_pct"] == pytest.approx(58.3333 / nernst_slope(25) * 100, abs=1e-3)
    # offset at pH 7: 170 - (-58.3333)*(4.01-7)
    assert a["offset_mv"] == pytest.approx(170.0 - 58.3333 * 2.99, abs=1e-3)


def test_calibrate_failure_and_marginal_status():
    low = calibrate_two((7.0, 5.0), (4.0, 170.0), 25)   # slope -55 -> 92.97 %
    assert low["status"] == "marginal"
    bad = calibrate_two((7.0, 0.0), (4.0, 140.0), 25)   # 46.7 -> 78.9 %
    assert bad["status"] == "fail"
    high = calibrate_two((7.0, 0.0), (4.0, 190.0), 25)  # 63.33 -> 107 %
    assert high["status"] == "fail"
    with pytest.raises(ValueError):
        calibrate_two((7.0, 0.0), (7.0, 10.0), 25)


@pytest.mark.parametrize("eff,off,expected", [
    (100, 0, "ok"),
    (95, 0, "ok"),
    (105, 0, "ok"),
    (105.01, 0, "fail"),
    (94.99, 0, "marginal"),
    (90, 0, "marginal"),
    (89.99, 0, "fail"),
    (100, 30, "ok"),
    (100, -30.01, "marginal"),
    (92, 31, "fail"),
    (80, 50, "fail"),
    (95, -45, "marginal"),
])
def test_calibration_status(eff, off, expected):
    assert calibration_status(eff, off) == expected


def test_ph_from_mv_same_temperature():
    cal = {"slope": -59.16, "offset_mv": 3.0, "temp_c": 25, "efficiency_pct": 100.0, "status": "ok"}
    assert ph_from_mv(3.0, cal, 25) == 7.0
    assert ph_from_mv(3.0 + 59.16 * 3, cal, 25) == pytest.approx(4.0, abs=1e-3)
    assert ph_from_mv(3.0 - 59.16, cal, 25) == pytest.approx(8.0, abs=1e-3)


def test_ph_from_mv_temperature_compensation():
    cal = {"slope": -59.16, "offset_mv": 0.0, "temp_c": 25}
    slope_50 = -59.16 * (50 + 273.15) / (25 + 273.15)
    expected = 7 + 100.0 / slope_50
    assert ph_from_mv(100.0, cal, 50) == pytest.approx(round(expected, 3), abs=1e-3)
    assert ph_from_mv(100.0, cal, 50) != ph_from_mv(100.0, cal, 25)
    slope_5 = -59.16 * (5 + 273.15) / (25 + 273.15)
    assert ph_from_mv(-100.0, cal, 5) == pytest.approx(round(7 - 100.0 / slope_5, 3), abs=1e-3)


def test_ph_from_mv_calibrated_at_other_temperature():
    cal = calibrate_two((7.0, 0.0), (4.0, 3 * 0.19841 * (15 + 273.15)), 15)
    assert cal["efficiency_pct"] == pytest.approx(100.0, abs=0.01)
    assert ph_from_mv(0.0, cal, 15) == 7.0
    # the same electrode at 15 C reads exactly pH 4 for the pH-4 voltage
    assert ph_from_mv(3 * 0.19841 * (15 + 273.15), cal, 15) == pytest.approx(4.0, abs=1e-3)
    # at 35 C the slope is larger in magnitude, so the same mv means a pH closer to 7
    p35 = ph_from_mv(3 * 0.19841 * (15 + 273.15), cal, 35)
    assert 4.0 < p35 < 4.3
