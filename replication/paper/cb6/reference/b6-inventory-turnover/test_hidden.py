import pytest

from turnover import (annualized_turns, average_inventory, by_month, days_inventory_outstanding, gmroi,
                      span_days, turnover_ratio)

R = [
    {"date": "2026-01-05", "on_hand_value": 2000, "cogs": 300},
    {"date": "2026-01-01", "on_hand_value": 1000, "cogs": 100},
    {"date": "2026-01-03", "on_hand_value": 2000, "cogs": 0},
    {"date": "2026-01-02", "on_hand_value": 3000, "cogs": 200},
]
FEB = [{"date": "2026-02-10", "on_hand_value": 4000, "cogs": 400},
       {"date": "2026-02-20", "on_hand_value": 2000, "cogs": 200}]


def test_span_counts_calendar_days_including_missing_ones():
    assert span_days(R) == 5            # Jan 1..Jan 5, Jan 4 has no record
    assert span_days(R[:1]) == 1
    assert span_days(R + FEB) == 51


def test_average_inventory_is_mean_over_all_records():
    assert average_inventory(R) == 2000.0
    assert average_inventory([{"date": "2026-01-01", "on_hand_value": 1, "cogs": 0},
                              {"date": "2026-01-02", "on_hand_value": 2, "cogs": 0}]) == 1.5


def test_turnover_ratio():
    assert turnover_ratio(R) == 0.3
    one = [{"date": "2026-03-01", "on_hand_value": 500, "cogs": 50}]
    assert turnover_ratio(one) == 0.1


def test_annualized_turns_uses_calendar_span():
    assert annualized_turns(R) == 21.9              # 0.3 * 365 / 5
    one = [{"date": "2026-03-01", "on_hand_value": 500, "cogs": 50}]
    assert annualized_turns(one) == 36.5
    assert annualized_turns(R, days_in_year=360) == 21.6


def test_days_inventory_outstanding():
    assert days_inventory_outstanding(R) == 16.67   # 2000 * 5 / 600
    one = [{"date": "2026-03-01", "on_hand_value": 500, "cogs": 50}]
    assert days_inventory_outstanding(one) == 10.0


def test_gmroi():
    assert gmroi(R, 1000) == 0.2
    assert gmroi(R, 500) == -0.05
    with pytest.raises(ValueError):
        gmroi(R, -1)


def test_zero_inventory_and_zero_cogs_give_none():
    z = [{"date": "2026-01-01", "on_hand_value": 0, "cogs": 0}, {"date": "2026-01-02", "on_hand_value": 0, "cogs": 5}]
    assert turnover_ratio(z) is None and annualized_turns(z) is None and gmroi(z, 100) is None
    assert days_inventory_outstanding(z) == 0.0
    nocogs = [{"date": "2026-01-01", "on_hand_value": 100, "cogs": 0}]
    assert days_inventory_outstanding(nocogs) is None
    assert turnover_ratio(nocogs) == 0.0


def test_by_month_uses_real_month_length():
    m = by_month(R + FEB)
    assert list(m) == ["2026-01", "2026-02"]
    assert m["2026-01"] == {"avg_inventory": 2000.0, "cogs": 600, "turns": 0.3, "dio": 103.33}   # 2000 * 31 / 600
    assert m["2026-02"] == {"avg_inventory": 3000.0, "cogs": 600, "turns": 0.2, "dio": 140.0}    # 3000 * 28 / 600


def test_by_month_leap_february_and_none_values():
    m = by_month([{"date": "2028-02-01", "on_hand_value": 1000, "cogs": 100},
                  {"date": "2028-03-01", "on_hand_value": 0, "cogs": 0}])
    assert m["2028-02"]["dio"] == 290.0             # 1000 * 29 / 100
    assert m["2028-03"] == {"avg_inventory": 0.0, "cogs": 0, "turns": None, "dio": None}


def test_validation():
    with pytest.raises(ValueError):
        turnover_ratio([])
    with pytest.raises(ValueError):
        span_days([])
    with pytest.raises(ValueError):
        average_inventory(R + [{"date": "2026-01-01", "on_hand_value": 5, "cogs": 5}])
    with pytest.raises(ValueError):
        by_month([{"date": "2026-01-01", "on_hand_value": -1, "cogs": 0}])
    with pytest.raises(ValueError):
        gmroi([{"date": "2026-01-01", "on_hand_value": 1, "cogs": -1}], 10)
