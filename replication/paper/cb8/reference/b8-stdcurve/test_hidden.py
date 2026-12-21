import pytest

from stdcurve import fit, residuals, predict_conc, refit, lod_loq


def test_fit_perfect_line():
    f = fit([0, 1, 2, 3], [1.0, 3.0, 5.0, 7.0])
    assert set(f) == {"slope", "intercept", "r2"}
    assert f["slope"] == pytest.approx(2.0)
    assert f["intercept"] == pytest.approx(1.0)
    assert f["r2"] == pytest.approx(1.0)


def test_fit_noisy():
    f = fit([1, 2, 3, 4, 5], [2.1, 3.9, 6.2, 7.8, 10.1])
    assert f["slope"] == pytest.approx(1.99, abs=1e-9)
    assert f["intercept"] == pytest.approx(0.05, abs=1e-9)
    assert 0.995 < f["r2"] < 1.0
    assert f["r2"] == pytest.approx(0.99731, abs=1e-4)


def test_fit_constant_signal_has_r2_one():
    f = fit([0, 1, 2, 3], [4.0, 4.0, 4.0, 4.0])
    assert f["slope"] == pytest.approx(0.0, abs=1e-12)
    assert f["intercept"] == pytest.approx(4.0)
    assert f["r2"] == 1.0


def test_fit_errors():
    for xs, ys in (([1], [1]), ([], []), ([1, 2], [1]), ([2, 2, 2], [1, 2, 3])):
        with pytest.raises(ValueError):
            fit(xs, ys)


def test_residuals():
    f = {"slope": 2.0, "intercept": 1.0, "r2": 1.0}
    assert residuals([0, 1, 2], [1.5, 3.0, 4.0], f) == pytest.approx([0.5, 0.0, -1.0])


def test_predict_conc_statuses():
    xs = [1.0, 2.0, 3.0, 4.0]
    f = {"slope": 2.0, "intercept": 1.0, "r2": 1.0}
    assert predict_conc(f, 7.0, xs) == {"conc": 3.0, "status": "in range"}
    assert predict_conc(f, 2.0, xs) == {"conc": 0.5, "status": "below"}
    assert predict_conc(f, 12.0, xs) == {"conc": 5.5, "status": "above"}


def test_predict_conc_endpoints_are_in_range():
    xs = [0.1, 0.2, 0.3, 0.4, 0.5]
    ys = [0.1 * 3.7 + 0.01, 0.2 * 3.7 + 0.01, 0.3 * 3.7 + 0.01, 0.4 * 3.7 + 0.01, 0.5 * 3.7 + 0.01]
    f = fit(xs, ys)
    assert predict_conc(f, ys[0], xs)["status"] == "in range"
    assert predict_conc(f, ys[-1], xs)["status"] == "in range"
    assert predict_conc(f, ys[-1], xs)["conc"] == 0.5
    assert predict_conc(f, ys[-1] + 0.01, xs)["status"] == "above"
    assert predict_conc(f, ys[0] - 0.01, xs)["status"] == "below"


def test_predict_conc_flat_curve_error():
    with pytest.raises(ValueError):
        predict_conc({"slope": 0.0, "intercept": 1.0, "r2": 1.0}, 1.0, [1, 2])


def test_refit_keeps_good_curve():
    xs = [0, 1, 2, 3, 4]
    ys = [0.0, 1.0, 2.0, 3.0, 4.0]
    out = refit(xs, ys)
    assert out["dropped"] == []
    assert out["slope"] == pytest.approx(1.0)
    assert set(out) == {"slope", "intercept", "r2", "dropped"}


def test_refit_drops_single_bad_point_negative_residual():
    xs = [0, 1, 2, 3, 4, 5]
    ys = [0.0, 1.0, 2.0, -2.0, 4.0, 5.0]   # point 3 is far BELOW the line (negative residual)
    out = refit(xs, ys, min_r2=0.99, min_points=4)
    assert out["dropped"] == [3]
    assert out["slope"] == pytest.approx(1.0)
    assert out["r2"] == pytest.approx(1.0)


def test_refit_dropped_uses_original_indices():
    xs = [0, 1, 2, 3, 4, 5, 6, 7]
    ys = [0.0, 1.0, 9.0, 3.0, 4.0, 5.0, 6.0, -6.0]
    out = refit(xs, ys, min_r2=0.999, min_points=4)
    assert out["dropped"] == [7, 2]
    assert out["slope"] == pytest.approx(1.0)
    assert out["r2"] == pytest.approx(1.0)


def test_refit_original_index_after_earlier_removal():
    xs = [0, 1, 2, 3, 4, 5, 6]
    ys = [0.0, 20.0, 2.0, 3.0, 4.0, 5.0, 16.0]
    out = refit(xs, ys, min_r2=0.9999, min_points=4)
    assert out["dropped"] == [1, 6]
    assert out["r2"] == pytest.approx(1.0)


def test_refit_stops_at_min_points():
    xs = [0, 1, 2, 3]
    ys = [0.0, 5.0, 1.0, 9.0]
    out = refit(xs, ys, min_r2=0.999, min_points=4)
    assert out["dropped"] == []
    out2 = refit(xs, ys, min_r2=0.999, min_points=3)
    assert len(out2["dropped"]) == 1
    assert out2["r2"] < 0.999


def test_lod_loq():
    lod, loq = lod_loq(0.02, 2.0)
    assert lod == pytest.approx(0.033)
    assert loq == pytest.approx(0.1)
    assert lod_loq(0.02, -2.0) == (lod, loq)
    assert lod_loq(0.0, 3.0) == (0.0, 0.0)
    for args in ((-0.1, 1.0), (0.1, 0)):
        with pytest.raises(ValueError):
            lod_loq(*args)
