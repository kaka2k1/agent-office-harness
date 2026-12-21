import pytest

from tolstack import gap_nominal, worst_case, rss, check_fit, contributions

HOUSING = {"name": "housing", "nominal": 50.0, "plus": 0.2, "minus": 0.2}
SHAFT = {"name": "shaft", "nominal": 30.0, "plus": 0.1, "minus": 0.1, "dir": -1}
BUSH = {"name": "bush", "nominal": 19.5, "plus": 0.05, "minus": 0.05, "dir": -1}
STACK = [HOUSING, SHAFT, BUSH]


def test_gap_nominal():
    assert gap_nominal(STACK) == 0.5
    assert gap_nominal([HOUSING]) == 50.0


def test_worst_case_with_subtracting_parts():
    lo, hi = worst_case(STACK)
    assert lo == pytest.approx(0.5 - 0.2 - 0.1 - 0.05)
    assert hi == pytest.approx(0.5 + 0.2 + 0.1 + 0.05)


def test_worst_case_asymmetric_negative_dir():
    parts = [{"name": "a", "nominal": 10.0, "plus": 0.3, "minus": 0.1, "dir": -1}]
    lo, hi = worst_case(parts)
    assert lo == pytest.approx(-10.3)
    assert hi == pytest.approx(-9.9)
    parts = [{"name": "a", "nominal": 10.0, "plus": 0.3, "minus": 0.1},
             {"name": "b", "nominal": 4.0, "plus": 0.0, "minus": 0.5, "dir": -1}]
    lo, hi = worst_case(parts)
    assert lo == pytest.approx(9.9 - 4.0)
    assert hi == pytest.approx(10.3 - 3.5)


def test_minus_defaults_to_plus():
    a = {"name": "a", "nominal": 5.0, "plus": 0.2}
    assert worst_case([a]) == pytest.approx((4.8, 5.2))


def test_rss_symmetric():
    lo, hi = rss(STACK)
    t = (0.2 ** 2 + 0.1 ** 2 + 0.05 ** 2) ** 0.5
    assert lo == pytest.approx(0.5 - t, abs=1e-6)
    assert hi == pytest.approx(0.5 + t, abs=1e-6)


def test_rss_asymmetric_shifts_mean():
    parts = [{"name": "a", "nominal": 10.0, "plus": 0.3, "minus": 0.1}]
    lo, hi = rss(parts)
    assert lo == pytest.approx(10.1 - 0.2)
    assert hi == pytest.approx(10.1 + 0.2)


def test_rss_asymmetric_negative_dir_and_mixed():
    parts = [{"name": "a", "nominal": 20.0, "plus": 0.4, "minus": 0.0},
             {"name": "b", "nominal": 5.0, "plus": 0.0, "minus": 0.2, "dir": -1}]
    # a: mean 20.2, half 0.2 ; b: mean -(5 - 0.1) = -4.9, half 0.1
    lo, hi = rss(parts)
    t = (0.2 ** 2 + 0.1 ** 2) ** 0.5
    assert lo == pytest.approx(15.3 - t, abs=1e-6)
    assert hi == pytest.approx(15.3 + t, abs=1e-6)


def test_check_fit_worst_and_margins():
    r = check_fit(STACK, 0.1, 1.0)
    assert set(r) == {"lo", "hi", "margin_min", "margin_max", "ok"}
    assert r["lo"] == pytest.approx(0.15)
    assert r["hi"] == pytest.approx(0.85)
    assert r["margin_min"] == pytest.approx(0.05)
    assert r["margin_max"] == pytest.approx(0.15)
    assert r["ok"] is True


def test_check_fit_boundaries_inclusive():
    r = check_fit(STACK, 0.15, 0.85)
    assert r["ok"] is True
    assert r["margin_min"] == 0.0 and r["margin_max"] == 0.0
    assert check_fit(STACK, 0.15)["ok"] is True
    assert check_fit(STACK, 0.16)["ok"] is False
    assert check_fit(STACK, 0.1, 0.84)["ok"] is False


def test_check_fit_no_max_and_rss_method():
    r = check_fit(STACK, 0.2, method="rss")
    assert r["margin_max"] is None
    assert r["ok"] is True
    r2 = check_fit(STACK, 0.2, method="worst")
    assert r2["ok"] is False
    with pytest.raises(ValueError):
        check_fit(STACK, 0.1, method="monte-carlo")


def test_contributions_sorted_and_tie_break():
    rows = contributions(STACK)
    assert rows[0] == ("housing", pytest.approx(0.04 / 0.0525 * 100, abs=0.01))
    assert [n for n, _ in rows] == ["housing", "shaft", "bush"]
    assert sum(p for _, p in rows) == pytest.approx(100.0, abs=0.02)
    tie = [{"name": "z", "nominal": 1, "plus": 0.1}, {"name": "a", "nominal": 1, "plus": 0.1}]
    assert contributions(tie) == [("a", 50.0), ("z", 50.0)]
    zero = [{"name": "q", "nominal": 1, "plus": 0}, {"name": "b", "nominal": 2}]
    assert contributions(zero) == [("b", 0.0), ("q", 0.0)]


def test_validation_errors():
    bad = [
        [],
        [{"name": "a", "nominal": 1, "plus": -0.1}],
        [{"name": "a", "nominal": 1, "plus": 0.1, "minus": -0.1}],
        [{"name": "a", "nominal": 1, "plus": 0.1, "dir": 2}],
        [{"nominal": 1, "plus": 0.1}],
        [{"name": "a", "plus": 0.1}],
    ]
    for parts in bad:
        for fn in (gap_nominal, worst_case, rss, contributions):
            with pytest.raises(ValueError):
                fn(parts)
