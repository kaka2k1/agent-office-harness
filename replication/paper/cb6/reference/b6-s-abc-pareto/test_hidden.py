import pytest

from abcclass import abc_report, classify, ranking, summary

BASE = {"a": 50, "b": 30, "c": 10, "d": 5, "e": 5}


def test_ranking_order_and_ties():
    items = {"z": 5, "b": 10, "a": 5, "m": 0}
    assert ranking(items) == [("b", 10), ("a", 5), ("z", 5), ("m", 0)]


def test_classify_basic():
    r = classify({"x": 90, "y": 6, "z": 4})
    assert r == {"x": "A", "y": "B", "z": "C"}


def test_item_crossing_threshold_stays_in_its_class():
    # x alone is 90% of the value, but it STARTS below 80% so it is class A
    r = classify({"x": 900, "y": 100})
    assert r["x"] == "A"
    assert r["y"] == "B"
    r2 = classify({"p": 1000, "q": 1})
    assert r2 == {"p": "A", "q": "C"}


def test_exact_boundaries():
    # cumulative-before of c is exactly 80 -> B ; of e exactly 95 -> C
    assert classify(BASE) == {"a": "A", "b": "A", "c": "B", "d": "B", "e": "C"}


def test_custom_thresholds():
    r = classify(BASE, a_pct=50, b_pct=90)
    assert r == {"a": "A", "b": "B", "c": "B", "d": "C", "e": "C"}
    r = classify(BASE, a_pct=100, b_pct=100)
    assert set(r.values()) == {"A"}


def test_tie_values_use_sku_order():
    r = classify({"b": 10, "a": 10, "c": 10, "d": 10, "e": 10}, a_pct=40, b_pct=80)
    # order a,b,c,d,e ; cum before = 0,10,20,30,40 of 50 -> pct 0,20,40,60,80
    assert r == {"a": "A", "b": "A", "c": "B", "d": "B", "e": "C"}


def test_zero_total_and_zero_values():
    assert classify({"a": 0, "b": 0}) == {"a": "C", "b": "C"}
    assert classify({}) == {}
    r = classify({"a": 10, "z": 0})
    assert r == {"a": "A", "z": "C"}


def test_summary_has_all_classes():
    s = summary(BASE)
    assert s == {"A": {"count": 2, "value": 80}, "B": {"count": 2, "value": 15}, "C": {"count": 1, "value": 5}}
    assert summary({"a": 5}) == {"A": {"count": 1, "value": 5}, "B": {"count": 0, "value": 0}, "C": {"count": 0, "value": 0}}


def test_report_rows():
    rows = abc_report({"x": 1, "y": 4})
    assert rows == [("y", 4, "A", 80.0), ("x", 1, "B", 100.0)]
    assert abc_report({"p": 1, "q": 2})[0] == ("q", 2, "A", 66.67)
    assert abc_report({"a": 0}) == [("a", 0, "C", 0.0)]


def test_validation():
    with pytest.raises(ValueError):
        classify({"a": -1})
    with pytest.raises(ValueError):
        classify({"a": 1}, a_pct=90, b_pct=80)
    with pytest.raises(ValueError):
        classify({"a": 1}, a_pct=0)
    with pytest.raises(ValueError):
        classify({"a": 1}, b_pct=101)
    with pytest.raises(ValueError):
        ranking({"a": -3})
