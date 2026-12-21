import pytest

from mrr import bridge, growth_rates, mrr_by_month, net_revenue_retention, prev_month


def ev(c, m, v):
    return {"customer": c, "month": m, "mrr": v}


E1 = [
    ev("a", "2025-10", 1000), ev("b", "2025-10", 2000),
    ev("c", "2025-11", 500), ev("c", "2025-12", 0),
    ev("d", "2025-12", 700),
    ev("b", "2026-01", 3000), ev("a", "2026-01", 400), ev("c", "2026-01", 800),
    ev("e", "2026-01", 900), ev("d", "2026-01", 0),
]


def test_prev_month_wraps_year():
    assert prev_month("2026-01") == "2025-12"
    assert prev_month("2026-03") == "2026-02"
    assert prev_month("2026-12") == "2026-11"


def test_mrr_by_month_carries_levels_forward():
    months = ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02"]
    assert mrr_by_month(E1, months) == {"2025-09": 0, "2025-10": 3000, "2025-11": 3500,
                                        "2025-12": 3700, "2026-01": 5100, "2026-02": 5100}


def test_bridge_january_all_movements():
    assert bridge(E1, "2026-01") == {"opening": 3700, "new": 900, "reactivation": 800, "expansion": 1000,
                                     "contraction": 600, "churn": 700, "closing": 5100}


def test_bridge_december_and_first_month():
    assert bridge(E1, "2025-12") == {"opening": 3500, "new": 700, "reactivation": 0, "expansion": 0,
                                     "contraction": 0, "churn": 500, "closing": 3700}
    assert bridge(E1, "2025-10") == {"opening": 0, "new": 3000, "reactivation": 0, "expansion": 0,
                                     "contraction": 0, "churn": 0, "closing": 3000}


def test_bridge_is_independent_of_event_order():
    assert bridge(list(reversed(E1)), "2026-01") == bridge(E1, "2026-01")
    assert mrr_by_month(list(reversed(E1)), ["2025-12"]) == {"2025-12": 3700}


def test_bridge_balances():
    for m in ("2025-10", "2025-11", "2025-12", "2026-01", "2026-02"):
        b = bridge(E1, m)
        assert b["closing"] == (b["opening"] + b["new"] + b["reactivation"] + b["expansion"]
                                - b["contraction"] - b["churn"])


def test_last_event_in_a_month_wins():
    events = [ev("f", "2026-01", 500), ev("f", "2026-01", 0), ev("f", "2026-02", 800),
              ev("g", "2026-01", 100), ev("g", "2026-01", 300)]
    jan = bridge(events, "2026-01")
    assert jan["new"] == 300 and jan["closing"] == 300 and jan["churn"] == 0
    feb = bridge(events, "2026-02")
    # f signed up and cancelled inside January: never active at a month end, so February is a NEW customer
    assert feb["new"] == 800 and feb["reactivation"] == 0 and feb["opening"] == 300 and feb["closing"] == 1100


def test_reactivation_after_a_gap_is_not_new():
    events = [ev("h", "2025-10", 100), ev("h", "2025-11", 0), ev("h", "2026-03", 200), ev("i", "2026-03", 50)]
    assert bridge(events, "2026-02")["closing"] == 0
    mar = bridge(events, "2026-03")
    assert mar["reactivation"] == 200 and mar["new"] == 50 and mar["opening"] == 0


def test_unchanged_levels_and_future_events_do_not_move_the_bridge():
    events = [ev("a", "2026-01", 100), ev("a", "2026-02", 100), ev("a", "2026-05", 999)]
    feb = bridge(events, "2026-02")
    assert feb == {"opening": 100, "new": 0, "reactivation": 0, "expansion": 0,
                   "contraction": 0, "churn": 0, "closing": 100}


def test_net_revenue_retention_excludes_new_and_reactivation():
    assert net_revenue_retention(E1, "2026-01") == 91.89     # (3700 + 1000 - 600 - 700) / 3700
    assert net_revenue_retention(E1, "2025-10") is None
    assert net_revenue_retention(E1, "2025-12") == pytest.approx(85.71, abs=0.005)


def test_growth_rates():
    months = ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01"]
    assert growth_rates(E1, months) == [None, 16.67, 5.71, 37.84]
    assert growth_rates(E1, ["2026-01"]) == []


def test_negative_mrr_rejected():
    with pytest.raises(ValueError):
        bridge([ev("a", "2026-01", -5)], "2026-01")
    with pytest.raises(ValueError):
        mrr_by_month([ev("a", "2026-01", -5)], ["2026-01"])
