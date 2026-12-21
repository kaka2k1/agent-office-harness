from scorecard import grade, on_time, ranking, report, score, vendor_stats

ORDERS = [
    {"vendor": "V1", "promised": "2024-03-10", "delivered": "2024-03-10", "qty_ordered": 100, "qty_received": 100, "defects": 3},
    {"vendor": "V1", "promised": "2024-03-15", "delivered": "2024-03-17", "qty_ordered": 50, "qty_received": 50, "defects": 0},
    {"vendor": "V3", "promised": "2024-03-05", "delivered": "2024-03-05", "qty_ordered": 20, "qty_received": 20, "defects": 0},
    {"vendor": "V2", "promised": "2024-04-01", "delivered": None, "qty_ordered": 10, "qty_received": 0, "defects": 0},
]


def test_on_time():
    assert on_time(ORDERS[0]) and not on_time(ORDERS[1]) and not on_time(ORDERS[3])


def test_vendor_stats():
    st = vendor_stats(ORDERS)
    assert list(st) == ["V1", "V3", "V2"]
    assert st["V1"] == {"orders": 2, "on_time_pct": 50.0, "fill_pct": 100.0, "defect_pct": 2.0}
    assert st["V2"] == {"orders": 1, "on_time_pct": 0.0, "fill_pct": 0.0, "defect_pct": 0.0}


def test_score_grade_ranking():
    st = vendor_stats(ORDERS)
    assert score(st["V1"]) == 74.6 and score(st["V3"]) == 100.0
    assert [grade(x) for x in (90, 89.9, 75, 74.9, 60, 59.9)] == ["A", "B", "B", "C", "C", "D"]
    assert ranking(ORDERS)[0] == ("V3", 100.0)
    assert [r[0] for r in ranking(ORDERS)] == ["V3", "V1", "V2"]


def test_report():
    rep = report(ORDERS)
    assert rep[0] == {"vendor": "V3", "orders": 1, "score": 100.0, "grade": "A"}
    assert rep[1]["grade"] == "C" and rep[1]["orders"] == 2
