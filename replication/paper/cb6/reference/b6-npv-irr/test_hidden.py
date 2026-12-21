import pytest

from cashflow import discounted_payback, irr, npv, payback_period, profitability_index


def test_npv_basic():
    assert npv(0.1, [-1000, 500, 500, 500]) == pytest.approx(243.43, abs=0.006)
    assert npv(0, [-100, 50, 60]) == 10.0
    assert npv(0.05, [100]) == 100.0
    assert npv(0.1, []) == 0.0


def test_npv_rate_validation_and_negative_rate():
    with pytest.raises(ValueError):
        npv(-1, [100, 100])
    with pytest.raises(ValueError):
        npv(-2, [100])
    assert npv(-0.5, [100, 100]) == 300.0


def test_irr_known_values():
    assert irr([-100, 110]) == pytest.approx(0.1, abs=1e-5)
    assert irr([-1000, 0, 0, 1331]) == pytest.approx(0.1, abs=1e-5)
    assert irr([-100, 60, 60]) == pytest.approx(0.130662, abs=1e-5)
    assert irr([-100, 90]) == pytest.approx(-0.1, abs=1e-5)


def test_irr_makes_npv_zero():
    flows = [-5000, 1200, 1500, 1800, 2100]
    r = irr(flows)
    assert abs(sum(cf / (1 + r) ** t for t, cf in enumerate(flows))) < 0.05


def test_irr_none_without_sign_change():
    assert irr([100, 200]) is None
    assert irr([-100, -50]) is None
    assert irr([]) is None
    assert irr([0, 0]) is None


def test_irr_none_when_outside_search_bracket():
    assert irr([-1, 20]) is None            # true IRR is 19, above the default hi = 10
    assert irr([-1, 20], hi=100) == pytest.approx(19.0, abs=1e-4)
    assert irr([-1000, 1]) is None          # true IRR is about -0.999, below lo = -0.99


def test_payback_interpolates_inside_period():
    assert payback_period([-1000, 400, 400, 400]) == 2.5
    assert payback_period([-1000, 500, 500]) == 2.0
    assert payback_period([-1000, 1500]) == 0.6667
    assert payback_period([-100, 30, 0, 80]) == 2.875


def test_payback_edge_cases():
    assert payback_period([]) is None
    assert payback_period([500, -100]) == 0.0
    assert payback_period([0, 10]) == 0.0
    assert payback_period([-100, 50]) is None
    assert payback_period([-100, 150, -200, 500]) == 0.6667   # first crossing counts


def test_discounted_payback():
    assert discounted_payback(0.1, [-1000, 600, 600]) == pytest.approx(1.9167, abs=2e-4)
    assert discounted_payback(0.5, [-1000, 600, 600]) is None
    assert payback_period([-1000, 600, 600]) == 1.6667
    assert discounted_payback(0, [-1000, 400, 400, 400]) == 2.5
    with pytest.raises(ValueError):
        discounted_payback(-1, [-10, 20])


def test_profitability_index():
    assert profitability_index(0.1, [-1000, 600, 600]) == 1.0413
    assert profitability_index(0, [-100, 50, 50]) == 1.0
    with pytest.raises(ValueError):
        profitability_index(0.1, [100, 50])
    with pytest.raises(ValueError):
        profitability_index(0.1, [])
