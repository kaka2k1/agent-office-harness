import pytest

from scorecard import grade, on_time, ranking, report, score, vendor_stats


def order(vendor, promised, delivered, ordered, received, defects=0):
    return {"vendor": vendor, "promised": promised, "delivered": delivered, "qty_ordered": ordered,
            "qty_received": received, "defects": defects}


O = [
    order("V1", "2024-03-10", "2024-03-10", 100, 100, 3),
    order("V1", "2024-03-15", "2024-03-17", 50, 50),
    order("V2", "2024-03-01", "2024-03-01", 10, 9),
    order("V2", "2024-04-01", None, 10, 0),
    order("V2", "2024-02-20", "2024-02-20", 10, 12, 1),
    order("V3", "2024-03-05", "2024-03-05", 20, 20),
]


def test_defaults_unchanged():
    assert ranking(O) == [("V3", 100.0), ("V1", 74.6), ("V2", 71.4)]
    st = vendor_stats(O)
    assert st["V2"] == {"orders": 3, "on_time_pct": 66.7, "fill_pct": 63.3, "defect_pct": 4.8}
    assert report(O)[1] == {"vendor": "V1", "orders": 2, "score": 74.6, "grade": "C"}


def test_on_time_grace():
    late2 = O[1]
    assert not on_time(late2) and not on_time(late2, 1)
    assert on_time(late2, 2) and on_time(late2, grace_days=3)
    assert not on_time(O[3], 100)                          # undelivered is never on time
    assert on_time(order("X", "2024-02-28", "2024-03-01", 1, 1), 2)   # leap year: 02-28 + 2 days = 03-01
    assert not on_time(order("X", "2024-02-28", "2024-03-02", 1, 1), 2)


def test_stats_with_grace_and_since():
    st = vendor_stats(O, 2)
    assert st["V1"]["on_time_pct"] == 100.0 and st["V2"]["on_time_pct"] == 66.7
    st = vendor_stats(O, since="2024-03-01")
    assert st["V2"] == {"orders": 2, "on_time_pct": 50.0, "fill_pct": 45.0, "defect_pct": 0.0}
    assert vendor_stats(O, 0, "2024-03-01") == st


def test_since_is_inclusive_and_can_remove_vendors():
    assert vendor_stats(O, since="2024-03-05")["V3"]["orders"] == 1
    st = vendor_stats(O, since="2024-03-06")
    assert "V3" not in st and set(st) == {"V1", "V2"}
    assert vendor_stats(O, since="2025-01-01") == {}
    assert ranking(O, since="2025-01-01") == [] and report(O, since="2025-01-01") == []


def test_grace_changes_ranking_and_score():
    assert ranking(O, grace_days=2) == [("V3", 100.0), ("V1", 99.6), ("V2", 71.4)]
    assert report(O, 2)[1] == {"vendor": "V1", "orders": 2, "score": 99.6, "grade": "A"}


def test_weights_are_normalized_by_their_sum():
    st = vendor_stats(O)
    assert score(st["V1"], {"on_time": 1, "fill": 1, "quality": 1}) == 82.7        # (50 + 100 + 98) / 3
    assert score(st["V1"], {"on_time": 2, "fill": 1, "quality": 1}) == 74.5        # (100 + 100 + 98) / 4
    assert score(st["V1"], {"on_time": 20, "fill": 10, "quality": 10}) == 74.5
    assert score(st["V1"], {"on_time": 0.5, "fill": 0.25, "quality": 0.25}) == 74.5
    assert score(st["V1"], None) == score(st["V1"]) == 74.6


def test_missing_weight_keys_are_zero():
    st = vendor_stats(O)
    assert score(st["V2"], {"on_time": 1}) == 66.7
    assert score(st["V1"], {"fill": 1, "quality": 1}) == 99.0
    assert ranking(O, weights={"on_time": 1}) == [("V3", 100.0), ("V2", 66.7), ("V1", 50.0)]
    assert ranking(O, 0, None, {"fill": 1, "quality": 1}) == [("V3", 100.0), ("V1", 99.0), ("V2", 79.2)]


def test_min_orders_counts_orders_after_since():
    assert [v for v, _ in ranking(O, min_orders=2)] == ["V1", "V2"]
    assert [v for v, _ in ranking(O, min_orders=3)] == ["V2"]
    assert ranking(O, min_orders=4) == []
    assert [v for v, _ in ranking(O, since="2024-03-01", min_orders=3)] == []
    assert ranking(O, 0, "2024-03-01", None, 2) == [("V1", 74.6), ("V2", 58.5)]


def test_report_all_parameters():
    rep = report(O, 2, "2024-03-01", {"on_time": 1, "fill": 1, "quality": 1}, 2)
    assert [r["vendor"] for r in rep] == ["V1", "V2"]
    assert rep[0] == {"vendor": "V1", "orders": 2, "score": 99.3, "grade": "A"}
    assert rep[1]["orders"] == 2 and rep[1]["score"] == 65.0 and rep[1]["grade"] == "C"


def test_grade_thresholds_still_apply_to_weighted_scores():
    rep = report(O, weights={"on_time": 1})
    assert [(r["vendor"], r["grade"]) for r in rep] == [("V3", "A"), ("V2", "C"), ("V1", "D")]
    assert grade(90) == "A" and grade(59.9) == "D"


def test_errors():
    st = vendor_stats(O)["V1"]
    for bad in ({}, {"on_time": 0}, {"speed": 1}, {"on_time": -1, "fill": 3}):
        with pytest.raises(ValueError):
            score(st, bad)
    with pytest.raises(ValueError):
        on_time(O[0], -1)
    with pytest.raises(ValueError):
        vendor_stats(O, -1)
    with pytest.raises(ValueError):
        ranking(O, min_orders=0)
    with pytest.raises(ValueError):
        report(O, min_orders=0)
