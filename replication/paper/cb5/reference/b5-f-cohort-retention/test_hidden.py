import pytest

from cohorts import cohort_of, cohort_sizes, retention_pct, retention_table

EV = [
    {"user": "u1", "date": "2024-02-10"}, {"user": "u1", "date": "2024-01-05"}, {"user": "u1", "date": "2024-04-01"},
    {"user": "u2", "date": "2024-01-20"}, {"user": "u2", "date": "2024-01-25"}, {"user": "u2", "date": "2024-02-02"},
    {"user": "u3", "date": "2024-02-03"}, {"user": "u3", "date": "2024-03-30"},
    {"user": "u4", "date": "2024-04-04"},
]

WEEKS = [
    {"user": "w1", "date": "2024-12-23"}, {"user": "w1", "date": "2024-12-30"},
    {"user": "w2", "date": "2025-01-01"}, {"user": "w2", "date": "2025-01-14"},
]


def test_defaults_unchanged():
    assert retention_table(EV) == {"2024-01": [2, 2, 0, 1], "2024-02": [1, 1, 0], "2024-04": [1]}
    assert retention_table(EV, "month", 1, None) == retention_table(EV)
    assert cohort_sizes(EV) == {"2024-01": 2, "2024-02": 1, "2024-04": 1}
    assert retention_pct(EV)["2024-02"] == [100.0, 100.0, 0.0]


def test_week_labels_use_iso_year():
    assert cohort_of([{"user": "a", "date": "2024-12-30"}], "week") == {"a": "2025-W01"}
    assert cohort_of([{"user": "a", "date": "2021-01-03"}], period="week") == {"a": "2020-W53"}
    assert cohort_of([{"user": "a", "date": "2024-03-04"}, {"user": "a", "date": "2024-01-01"}], "week") == {"a": "2024-W01"}
    assert cohort_of([{"user": "a", "date": "2024-03-04"}], "week") == {"a": "2024-W10"}


def test_week_retention_across_year_boundary():
    # w1: first seen 2024-W52, then 2025-W01; w2: 2025-W01 then 2025-W03. Last period of the data: 2025-W03.
    assert retention_table(WEEKS, "week") == {"2024-W52": [1, 1, 0, 0], "2025-W01": [1, 0, 1]}
    assert cohort_sizes(WEEKS, "week") == {"2024-W52": 1, "2025-W01": 1}


def test_week_boundaries_monday_to_sunday():
    ev = [{"user": "a", "date": "2024-03-03"},    # Sunday of 2024-W09
          {"user": "a", "date": "2024-03-04"},    # Monday of 2024-W10
          {"user": "a", "date": "2024-03-10"},    # Sunday of 2024-W10
          {"user": "b", "date": "2024-03-04"}]
    assert retention_table(ev, "week") == {"2024-W09": [1, 1], "2024-W10": [1]}


def test_month_across_year_boundary_with_gap():
    ev = [{"user": "a", "date": "2023-11-30"}, {"user": "a", "date": "2024-02-01"}]
    assert retention_table(ev) == {"2023-11": [1, 0, 0, 1]}


def test_min_size_drops_cohorts_but_not_row_length():
    ev = [{"user": "a", "date": "2024-01-10"}, {"user": "b", "date": "2024-01-11"},
          {"user": "c", "date": "2024-05-02"}, {"user": "c", "date": "2024-08-09"}]
    full = retention_table(ev)
    assert full["2024-01"] == [2, 0, 0, 0, 0, 0, 0, 0] and full["2024-05"] == [1, 0, 0, 1]
    t = retention_table(ev, min_size=2)
    assert t == {"2024-01": [2, 0, 0, 0, 0, 0, 0, 0]}
    t = retention_table(ev, "month", 2)
    assert list(t) == ["2024-01"] and len(t["2024-01"]) == 8
    assert retention_pct(ev, "month", 2) == {"2024-01": [100.0] + [0.0] * 7}


def test_min_size_in_sizes_and_threshold_inclusive():
    assert cohort_sizes(EV, min_size=2) == {"2024-01": 2}
    assert cohort_sizes(EV, "month", 3) == {}
    assert retention_table(EV, min_size=3) == {}
    assert retention_pct(EV, min_size=3) == {}
    assert cohort_sizes(WEEKS, "week", 2) == {}


def test_max_periods_truncates_rows():
    assert retention_table(EV, max_periods=2) == {"2024-01": [2, 2], "2024-02": [1, 1], "2024-04": [1]}
    assert retention_table(EV, "month", 1, 1) == {"2024-01": [2], "2024-02": [1], "2024-04": [1]}
    assert retention_table(EV, max_periods=50) == retention_table(EV)
    assert retention_table(WEEKS, "week", 1, 3) == {"2024-W52": [1, 1, 0], "2025-W01": [1, 0, 1]}


def test_pct_with_all_params():
    assert retention_pct(EV, "month", 1, 2) == {"2024-01": [100.0, 100.0], "2024-02": [100.0, 100.0], "2024-04": [100.0]}
    ev = [{"user": u, "date": "2024-01-01"} for u in "abc"] + [{"user": "a", "date": "2024-02-01"},
                                                              {"user": "b", "date": "2024-03-01"}]
    assert retention_pct(ev) == {"2024-01": [100.0, 33.3, 33.3]}
    assert retention_pct(ev, max_periods=2, period="month") == {"2024-01": [100.0, 33.3]}


def test_user_counted_once_per_period_week():
    ev = [{"user": "a", "date": "2024-03-04"}, {"user": "a", "date": "2024-03-05"}, {"user": "a", "date": "2024-03-11"},
          {"user": "a", "date": "2024-03-12"}]
    assert retention_table(ev, "week") == {"2024-W10": [1, 1]}


def test_empty_and_invalid_params():
    assert retention_table([], "week") == {} and retention_pct([], "week", 2, 3) == {}
    with pytest.raises(ValueError):
        retention_table(EV, period="day")
    with pytest.raises(ValueError):
        cohort_of(EV, "year")
    with pytest.raises(ValueError):
        cohort_sizes(EV, "month", 0)
    with pytest.raises(ValueError):
        retention_table(EV, "month", 0)
    with pytest.raises(ValueError):
        retention_pct(EV, "month", 1, 0)
    with pytest.raises(ValueError):
        retention_table(EV, max_periods=-3)
