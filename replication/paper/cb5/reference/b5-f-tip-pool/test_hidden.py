import pytest

from tips import format_payout, payout_report, pool_summary, split_pool

E1 = [
    {"name": "Ann", "hours": 4, "role": "server"},
    {"name": "Bob", "hours": 4, "role": "server"},
    {"name": "Cy", "hours": 2, "role": "busser"},
]


def test_defaults_unchanged():
    assert split_pool(1000, E1) == {"Ann": 400, "Bob": 400, "Cy": 200}
    assert split_pool(1000, E1, None, 0) == {"Ann": 400, "Bob": 400, "Cy": 200}


def test_role_weights_largest_remainder():
    r = split_pool(1000, E1, {"busser": 0.5})
    assert r == {"Ann": 445, "Bob": 444, "Cy": 111}
    assert sum(r.values()) == 1000


def test_role_weight_zero_stays_listed():
    r = split_pool(1000, E1, role_weights={"busser": 0})
    assert r == {"Ann": 500, "Bob": 500, "Cy": 0}
    assert payout_report(1000, E1, {"busser": 0}) == [("Ann", 500), ("Bob", 500), ("Cy", 0)]


def test_missing_role_and_missing_key_weigh_one():
    e = [{"name": "A", "hours": 2, "role": "host"}, {"name": "B", "hours": 2}, {"name": "C", "hours": 2, "role": "bar"}]
    assert split_pool(600, e, {"bar": 2}) == {"A": 150, "B": 150, "C": 300}


def test_weights_accumulate_across_entries_of_one_person():
    e = [{"name": "Eve", "hours": 2, "role": "server"}, {"name": "Eve", "hours": 2, "role": "busser"},
         {"name": "Fay", "hours": 3, "role": "server"}]
    # Eve weighted 2 + 1 = 3, Fay 3
    assert split_pool(1001, e, {"busser": 0.5}) == {"Eve": 501, "Fay": 500}


def test_min_hours_uses_person_total_and_is_inclusive():
    e = [{"name": "Ann", "hours": 4}, {"name": "Bob", "hours": 3.5},
         {"name": "Cy", "hours": 2}, {"name": "Cy", "hours": 2}]
    assert split_pool(900, e, min_hours=4) == {"Ann": 450, "Bob": 0, "Cy": 450}


def test_min_hours_uses_raw_hours_not_weighted():
    e = [{"name": "Ann", "hours": 4, "role": "busser"}, {"name": "Bob", "hours": 6, "role": "server"}]
    # Ann raw 4 >= 4 (eligible) although weighted hours are only 2
    assert split_pool(900, e, {"busser": 0.5}, 4) == {"Ann": 225, "Bob": 675}
    assert split_pool(800, e, {"busser": 0.5}, 4) == {"Ann": 200, "Bob": 600}


def test_report_order_with_new_params():
    e = [{"name": "Zed", "hours": 5}, {"name": "Amy", "hours": 5}, {"name": "Kim", "hours": 1}]
    assert payout_report(1100, e, None, 2) == [("Amy", 550), ("Zed", 550), ("Kim", 0)]
    assert format_payout(payout_report(1000, E1, {"busser": 0.5})) == "Ann: 4.45\nBob: 4.44\nCy: 1.11"


def test_summary_new_key():
    e = [{"name": "Ann", "hours": 4}, {"name": "Bob", "hours": 3.5}, {"name": "Cy", "hours": 4}, {"name": "Al", "hours": 1}]
    s = pool_summary(900, e, min_hours=4)
    assert s["ineligible"] == ["Al", "Bob"]
    assert s["total"] == 900 and s["recipients"] == 2 and s["top"] == "Ann"
    s2 = pool_summary(1000, E1)
    assert s2["ineligible"] == [] and s2["recipients"] == 3


def test_summary_recipients_excludes_zero_weight():
    s = pool_summary(1000, E1, {"busser": 0})
    assert s["recipients"] == 2 and s["ineligible"] == []


def test_errors():
    with pytest.raises(ValueError):
        split_pool(100, E1, {"server": -1})
    with pytest.raises(ValueError):
        split_pool(100, E1, None, -1)
    with pytest.raises(ValueError):
        split_pool(100, E1, None, 10)
    with pytest.raises(ValueError):
        pool_summary(100, E1, {"server": 0, "busser": 0})
    with pytest.raises(ValueError):
        payout_report(-5, E1)
