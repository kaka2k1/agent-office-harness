from cohorts import cohort_of, cohort_sizes, first_seen, format_table, month_of, retention_pct, retention_table

EVENTS = [
    {"user": "u1", "date": "2024-02-10"}, {"user": "u1", "date": "2024-01-05"}, {"user": "u1", "date": "2024-04-01"},
    {"user": "u2", "date": "2024-01-20"}, {"user": "u2", "date": "2024-01-25"}, {"user": "u2", "date": "2024-02-02"},
    {"user": "u3", "date": "2024-02-03"}, {"user": "u3", "date": "2024-03-30"},
    {"user": "u4", "date": "2024-04-04"},
]


def test_month_and_first_seen():
    assert month_of("2024-03-09") == "2024-03"
    assert first_seen(EVENTS)["u1"] == "2024-01-05"
    assert cohort_of(EVENTS) == {"u1": "2024-01", "u2": "2024-01", "u3": "2024-02", "u4": "2024-04"}


def test_sizes():
    assert cohort_sizes(EVENTS) == {"2024-01": 2, "2024-02": 1, "2024-04": 1}


def test_retention_table():
    assert retention_table(EVENTS) == {"2024-01": [2, 2, 0, 1], "2024-02": [1, 1, 0], "2024-04": [1]}
    assert retention_table([]) == {}


def test_year_boundary():
    ev = [{"user": "a", "date": "2023-11-30"}, {"user": "a", "date": "2024-02-01"}]
    assert retention_table(ev) == {"2023-11": [1, 0, 0, 1]}


def test_pct_and_format():
    assert retention_pct(EVENTS)["2024-01"] == [100.0, 100.0, 0.0, 50.0]
    assert format_table({"2024-02": [1, 1, 0], "2024-04": [1]}) == "2024-02: 1 1 0\n2024-04: 1"
