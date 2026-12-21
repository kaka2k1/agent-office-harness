import pytest

from budget import analyze, cumulative, rank_adverse, summary, variance

LINES = [
    {"name": "sales", "kind": "revenue", "budget": 10000, "actual": 9000},
    {"name": "rent", "kind": "expense", "budget": 3000, "actual": 3000},
    {"name": "ads", "kind": "expense", "budget": 2000, "actual": 2100},
    {"name": "travel", "kind": "expense", "budget": 1000, "actual": 1300},
    {"name": "software", "kind": "expense", "budget": 500, "actual": 400},
    {"name": "misc", "kind": "expense", "budget": 0, "actual": 120},
    {"name": "fees", "kind": "revenue", "budget": 400, "actual": 450},
    {"name": "legal", "kind": "expense", "budget": 800, "actual": 1100},
]


def test_expense_over_budget_is_adverse_under_is_favourable():
    assert variance(1000, 1100, "expense") == {"amount": 100, "pct": 10.0, "status": "adverse"}
    assert variance(1000, 900, "expense") == {"amount": -100, "pct": -10.0, "status": "favourable"}


def test_revenue_over_budget_is_favourable_under_is_adverse():
    assert variance(1000, 1100, "revenue") == {"amount": 100, "pct": 10.0, "status": "favourable"}
    assert variance(1000, 900, "revenue") == {"amount": -100, "pct": -10.0, "status": "adverse"}


def test_on_target():
    assert variance(1000, 1000, "expense") == {"amount": 0, "pct": 0.0, "status": "on_target"}
    assert variance(0, 0, "revenue") == {"amount": 0, "pct": None, "status": "on_target"}


def test_zero_budget_has_no_pct():
    assert variance(0, 50, "expense") == {"amount": 50, "pct": None, "status": "adverse"}
    assert variance(0, 50, "revenue") == {"amount": 50, "pct": None, "status": "favourable"}


def test_pct_is_relative_to_budget_and_rounded_half_away_from_zero():
    assert variance(3, 4, "revenue")["pct"] == 33.33
    assert variance(800, 801, "revenue")["pct"] == 0.13      # 0.125 -> 0.13
    assert variance(800, 799, "revenue")["pct"] == -0.13     # -0.125 -> -0.13
    assert variance(200, 201, "expense")["pct"] == 0.5
    assert variance(8, 10, "expense")["pct"] == 25.0


def test_invalid_inputs():
    with pytest.raises(ValueError):
        variance(100, 100, "profit")
    with pytest.raises(ValueError):
        variance(-1, 100, "expense")
    with pytest.raises(ValueError):
        variance(100, -1, "revenue")


def test_analyze_flags_with_default_tolerance():
    res = analyze(LINES)
    flags = {r["name"]: r["flag"] for r in res}
    assert flags == {"sales": True, "rent": False, "ads": False, "travel": True,
                     "software": False, "misc": True, "fees": False, "legal": True}
    assert [r["name"] for r in res] == [ln["name"] for ln in LINES]
    assert res[0] == {"name": "sales", "kind": "revenue", "amount": -1000, "pct": -10.0,
                      "status": "adverse", "flag": True}


def test_analyze_tolerance_is_strict_and_configurable():
    ads = [ln for ln in LINES if ln["name"] == "ads"]      # exactly 5.0 %
    assert analyze(ads)[0]["flag"] is False                # 5.0 is not > 5
    assert analyze(ads, tolerance_pct=4.9)[0]["flag"] is True
    assert analyze(ads, 0)[0]["flag"] is True
    fav = [ln for ln in LINES if ln["name"] == "software"]
    assert analyze(fav, 0)[0]["flag"] is False             # favourable lines are never flagged


def test_summary():
    s = summary(LINES)
    assert s == {"revenue_budget": 10400, "revenue_actual": 9450,
                 "expense_budget": 7300, "expense_actual": 8020,
                 "net_budget": 3100, "net_actual": 1430, "net_variance": -1670}
    assert summary([]) == {"revenue_budget": 0, "revenue_actual": 0, "expense_budget": 0,
                           "expense_actual": 0, "net_budget": 0, "net_actual": 0, "net_variance": 0}
    with pytest.raises(ValueError):
        summary([{"name": "x", "kind": "other", "budget": 1, "actual": 1}])


def test_rank_adverse_ties_by_name_and_limit():
    assert rank_adverse(LINES) == ["sales", "legal", "travel"]
    assert rank_adverse(LINES, top=5) == ["sales", "legal", "travel", "misc", "ads"]
    assert rank_adverse(LINES, top=1) == ["sales"]
    assert rank_adverse([], 3) == []


def test_cumulative_only_reported_months():
    rows = cumulative([100, 100, 100, 100], [90, 120])
    assert rows == [{"month": 1, "budget": 100, "actual": 90, "variance": -10},
                    {"month": 2, "budget": 200, "actual": 210, "variance": 10}]
    assert cumulative([100, 100], []) == []
    assert len(cumulative([5, 5, 5], [1, 2, 3])) == 3
    with pytest.raises(ValueError):
        cumulative([100], [1, 2])
