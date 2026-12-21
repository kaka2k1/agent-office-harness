import datetime as dt

import pytest

from fiscalcal import fy_start, locate, period_calendar, period_range, weeks_in_year

D = dt.date


def test_fy_start_is_first_monday_on_or_after_jan1():
    assert fy_start(2024) == D(2024, 1, 1)   # Jan 1 is a Monday
    assert fy_start(2025) == D(2025, 1, 6)
    assert fy_start(2026) == D(2026, 1, 5)
    assert fy_start(2023) == D(2023, 1, 2)
    assert fy_start(2020) == D(2020, 1, 6)
    for y in range(2000, 2040):
        assert fy_start(y).weekday() == 0
        assert 1 <= fy_start(y).day <= 7 and fy_start(y).month == 1


def test_weeks_in_year_52_or_53():
    assert weeks_in_year(2024) == 53
    assert weeks_in_year(2025) == 52
    assert weeks_in_year(2026) == 52
    assert weeks_in_year(2029) == 53
    for y in range(2000, 2040):
        assert weeks_in_year(y) in (52, 53)
        assert (fy_start(y + 1) - fy_start(y)).days == 7 * weeks_in_year(y)


def test_period_calendar_52_week_year():
    cal = period_calendar(2025)
    assert len(cal) == 12
    assert [c[3] for c in cal] == [4, 4, 5, 4, 4, 5, 4, 4, 5, 4, 4, 5]
    assert cal[0] == (1, D(2025, 1, 6), D(2025, 2, 2), 4)
    assert cal[1] == (2, D(2025, 2, 3), D(2025, 3, 2), 4)
    assert cal[2] == (3, D(2025, 3, 3), D(2025, 4, 6), 5)
    assert cal[-1][2] == D(2026, 1, 4)   # day before the next fiscal year


def test_period_calendar_53_week_year_extra_week_in_p12():
    cal = period_calendar(2024)
    assert [c[3] for c in cal] == [4, 4, 5, 4, 4, 5, 4, 4, 5, 4, 4, 6]
    assert cal[11] == (12, D(2024, 11, 25), D(2025, 1, 5), 6)
    assert sum(c[3] for c in cal) == 53


def test_calendar_is_contiguous_for_many_years():
    for y in range(2018, 2036):
        cal = period_calendar(y)
        assert cal[0][1] == fy_start(y)
        for a, b in zip(cal, cal[1:]):
            assert b[1] == a[2] + dt.timedelta(days=1)
        assert cal[-1][2] == fy_start(y + 1) - dt.timedelta(days=1)


def test_period_range():
    assert period_range(2025, 1) == (D(2025, 1, 6), D(2025, 2, 2))
    assert period_range(2024, 12) == (D(2024, 11, 25), D(2025, 1, 5))
    for bad in (0, 13, -1, 1.0, True, "1"):
        with pytest.raises(ValueError):
            period_range(2025, bad)


def test_locate_basic():
    assert locate(D(2025, 1, 6)) == {"fy": 2025, "quarter": 1, "period": 1, "week_of_period": 1, "week_of_year": 1}
    assert locate(D(2025, 3, 3)) == {"fy": 2025, "quarter": 1, "period": 3, "week_of_period": 1, "week_of_year": 9}
    assert locate(D(2025, 4, 6)) == {"fy": 2025, "quarter": 1, "period": 3, "week_of_period": 5, "week_of_year": 13}
    assert locate(D(2025, 4, 7)) == {"fy": 2025, "quarter": 2, "period": 4, "week_of_period": 1, "week_of_year": 14}


def test_early_january_belongs_to_previous_fiscal_year():
    r = locate(D(2025, 1, 2))
    assert r["fy"] == 2024 and r["period"] == 12 and r["quarter"] == 4
    assert r["week_of_period"] == 6 and r["week_of_year"] == 53
    r = locate(D(2026, 1, 4))   # last day of FY2025 (a 52-week year)
    assert r == {"fy": 2025, "quarter": 4, "period": 12, "week_of_period": 5, "week_of_year": 52}
    assert locate(D(2026, 1, 5))["fy"] == 2026


def test_year_boundary_in_december():
    # FY2024 runs to 2025-01-05, so late December 2024 is still FY2024
    assert locate(D(2024, 12, 31))["fy"] == 2024
    r = locate(D(2024, 12, 30))
    assert r["week_of_period"] == 6 and r["week_of_year"] == 53
    # FY2025 ends 2026-01-04, so Dec 2025 stays in FY2025
    assert locate(D(2025, 12, 31)) == {"fy": 2025, "quarter": 4, "period": 12, "week_of_period": 5, "week_of_year": 52}


def test_datetime_accepted_and_bad_type():
    assert locate(dt.datetime(2025, 1, 6, 23, 59)) == locate(D(2025, 1, 6))
    with pytest.raises(TypeError):
        locate("2025-01-06")
    with pytest.raises(TypeError):
        locate(20250106)


def test_every_day_maps_to_consistent_period():
    d = D(2024, 1, 1)
    seen = 0
    while d <= D(2026, 1, 4):
        r = locate(d)
        s, e = period_range(r["fy"], r["period"])
        assert s <= d <= e
        assert r["quarter"] == (r["period"] - 1) // 3 + 1
        d += dt.timedelta(days=11)
        seen += 1
    assert seen > 50
