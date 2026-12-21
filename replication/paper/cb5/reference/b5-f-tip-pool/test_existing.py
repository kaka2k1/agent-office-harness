import pytest

from tips import format_payout, hours_by_person, payout_report, pool_summary, split_pool

ENTRIES = [
    {"name": "Ann", "hours": 4, "role": "server"},
    {"name": "Bob", "hours": 4, "role": "server"},
    {"name": "Cy", "hours": 2, "role": "busser"},
]


def test_hours_by_person_merges():
    e = ENTRIES + [{"name": "Cy", "hours": 1.5, "role": "host"}]
    assert hours_by_person(e) == {"Ann": 4, "Bob": 4, "Cy": 3.5}


def test_split_proportional():
    assert split_pool(1000, ENTRIES) == {"Ann": 400, "Bob": 400, "Cy": 200}


def test_largest_remainder_and_sum():
    r = split_pool(100, ENTRIES + [{"name": "Dee", "hours": 3, "role": "host"}])
    assert sum(r.values()) == 100
    r = split_pool(10, [{"name": "B", "hours": 1}, {"name": "A", "hours": 1}, {"name": "C", "hours": 1}])
    assert r == {"A": 4, "B": 3, "C": 3}


def test_report_and_format():
    rep = payout_report(1000, ENTRIES)
    assert rep == [("Ann", 400), ("Bob", 400), ("Cy", 200)]
    assert format_payout(rep) == "Ann: 4.00\nBob: 4.00\nCy: 2.00"


def test_summary():
    s = pool_summary(1000, ENTRIES)
    assert s["total"] == 1000 and s["recipients"] == 3 and s["top"] == "Ann"


def test_errors():
    with pytest.raises(ValueError):
        split_pool(-1, ENTRIES)
    with pytest.raises(ValueError):
        split_pool(100, [{"name": "A", "hours": 0}])
    with pytest.raises(ValueError):
        split_pool(100, [{"name": "A", "hours": -1}])
