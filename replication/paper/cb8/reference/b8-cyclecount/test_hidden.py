import pytest

from cyclecount import accuracy_pct, classify, reconcile, within_tolerance


def I(sku, system, counted, cost=100, recount=None):
    d = {"sku": sku, "system_qty": system, "counted_qty": counted, "unit_cost_cents": cost}
    if recount is not None:
        d["recount_qty"] = recount
    return d


def test_tolerance_absolute_and_percent_inclusive():
    assert within_tolerance(2, 10, 1) is True            # abs_tol 2 inclusive
    assert within_tolerance(-2, 10, 1) is True
    assert within_tolerance(3, 10, 1) is False
    assert within_tolerance(4, 200, 1) is True           # 400 <= 200*2 inclusive
    assert within_tolerance(5, 200, 1) is False
    assert within_tolerance(5, 200, 1, pct_tol=3) is True
    assert within_tolerance(3, 0, 1) is False            # system 0: only abs_tol


def test_tolerance_value_cap_always_applies():
    assert within_tolerance(10, 1000, 500) is True       # 10*500 == 5000 inclusive
    assert within_tolerance(10, 1000, 501) is False
    assert within_tolerance(1, 1000, 5001) is False      # tiny diff but too valuable
    assert within_tolerance(1, 1000, 5001, value_cap_cents=6000) is True


def test_classify_match_adjust_recount():
    assert classify(I("a", 10, 10)) == {"sku": "a", "status": "match", "final_qty": 10, "delta": 0}
    assert classify(I("a", 10, 8)) == {"sku": "a", "status": "adjust", "final_qty": 8, "delta": -2}
    assert classify(I("a", 10, 15)) == {"sku": "a", "status": "recount", "final_qty": None, "delta": None}
    r = classify({"sku": "a", "system_qty": 10, "counted_qty": 15, "unit_cost_cents": 1, "recount_qty": None})
    assert r["status"] == "recount"


def test_classify_recount_replaces_count():
    assert classify(I("a", 10, 15, recount=10)) == {"sku": "a", "status": "match", "final_qty": 10, "delta": 0}
    assert classify(I("a", 10, 15, recount=11)) == {"sku": "a", "status": "adjust", "final_qty": 11, "delta": 1}
    assert classify(I("a", 10, 15, recount=20)) == {"sku": "a", "status": "investigate", "final_qty": 20, "delta": 10}
    assert classify(I("a", 10, 15, recount=0)) == {"sku": "a", "status": "investigate", "final_qty": 0, "delta": -10}


def test_classify_recount_ignored_when_first_count_ok():
    assert classify(I("a", 10, 9, recount=50)) == {"sku": "a", "status": "adjust", "final_qty": 9, "delta": -1}
    assert classify(I("a", 10, 10, recount=50))["status"] == "match"


def test_classify_value_cap_forces_recount():
    item = I("gold", 1000, 1001, cost=6000)          # 1 unit * 6000 > 5000
    assert classify(item)["status"] == "recount"
    assert classify(dict(item, recount_qty=1001))["status"] == "investigate"
    assert classify(dict(item, recount_qty=1000))["status"] == "match"
    assert classify(item, value_cap_cents=6000)["status"] == "adjust"


def test_classify_validation():
    with pytest.raises(ValueError):
        classify(I("a", -1, 0))
    with pytest.raises(ValueError):
        classify(I("a", 1, -1))
    with pytest.raises(ValueError):
        classify(I("a", 1, 1, cost=-1))
    with pytest.raises(ValueError):
        classify({"sku": "a", "system_qty": 10, "counted_qty": 50, "unit_cost_cents": 1, "recount_qty": -3})


def test_accuracy_half_up():
    assert accuracy_pct(1, 16) == 6.3
    assert accuracy_pct(5, 16) == 31.3
    assert accuracy_pct(1, 8) == 12.5
    assert accuracy_pct(3, 16) == 18.8
    assert accuracy_pct(1, 3) == 33.3
    assert accuracy_pct(2, 3) == 66.7
    assert accuracy_pct(4, 4) == 100.0
    assert accuracy_pct(0, 5) == 0.0
    assert accuracy_pct(0, 0) is None


def test_reconcile_report():
    items = [
        I("d", 10, 10, cost=100),
        I("c", 100, 98, cost=250),            # adjust -2 -> -500
        I("b", 50, 53, cost=400, recount=50),  # recount match
        I("a", 20, 30),                        # recount needed
        I("e", 40, 41, cost=300),              # adjust +1 -> +300
        I("f", 10, 30, recount=40),            # investigate
        I("g", 10, 7, cost=1000),              # 3 > abs_tol, 30% > 2%: recount
    ]
    r = reconcile(items)
    assert [x["sku"] for x in r["results"]] == ["d", "c", "b", "a", "e", "f", "g"]
    assert r["by_status"] == {"match": ["b", "d"], "adjust": ["c", "e"], "recount": ["a", "g"], "investigate": ["f"]}
    assert r["adjustments"] == [{"sku": "c", "delta": -2, "value_cents": -500}, {"sku": "e", "delta": 1, "value_cents": 300}]
    assert (r["shrink_cents"], r["gain_cents"], r["net_cents"]) == (500, 300, -200)
    assert r["accuracy_pct"] == 28.6


def test_reconcile_params_empty_and_duplicates():
    r = reconcile([])
    assert r["results"] == [] and r["adjustments"] == [] and r["accuracy_pct"] is None
    assert r["by_status"] == {"match": [], "adjust": [], "recount": [], "investigate": []}
    assert (r["shrink_cents"], r["gain_cents"], r["net_cents"]) == (0, 0, 0)
    items = [I("a", 100, 95)]
    assert reconcile(items)["by_status"]["recount"] == ["a"]
    assert reconcile(items, abs_tol=5)["by_status"]["adjust"] == ["a"]
    assert reconcile(items, pct_tol=5)["by_status"]["adjust"] == ["a"]
    with pytest.raises(ValueError):
        reconcile([I("a", 1, 1), I("a", 2, 2)])


def test_reconcile_accuracy_boundary_case():
    items = [I("s%d" % i, 10, 10 if i == 0 else 100) for i in range(16)]
    assert reconcile(items)["accuracy_pct"] == 6.3
