import pytest

from basket import pair_rules, recommend

B = [
    ["milk", "bread"],
    ["milk", "bread", "eggs"],
    ["milk", "eggs"],
    ["bread", "butter"],
    ["milk", "bread", "butter"],
]


def rule(rules, lhs, rhs):
    for r in rules:
        if r["lhs"] == lhs and r["rhs"] == rhs:
            return r
    return None


def test_rule_metrics():
    rules = pair_rules(B, 0.2, 0.0)
    r = rule(rules, "milk", "bread")
    # milk in 4 baskets, bread in 4, both in 3, N = 5
    assert r["support"] == 0.6
    assert r["confidence"] == 0.75
    assert r["lift"] == 0.9375
    r2 = rule(rules, "eggs", "milk")
    assert r2["confidence"] == 1.0 and r2["support"] == 0.4
    assert r2["lift"] == 1.25


def test_rules_are_directional_both_ways():
    rules = pair_rules(B, 0.2, 0.0)
    assert rule(rules, "butter", "bread")["confidence"] == 1.0
    assert rule(rules, "bread", "butter")["confidence"] == 0.5


def test_min_support_is_inclusive_and_relative_to_all_baskets():
    rules = pair_rules(B, 0.4, 0.0)
    pairs = {(r["lhs"], r["rhs"]) for r in rules}
    assert ("eggs", "milk") in pairs and ("milk", "eggs") in pairs   # support exactly 0.4
    assert ("bread", "butter") in pairs                              # bread+butter in 2 of 5 -> 0.4
    assert ("eggs", "butter") not in pairs                           # never together
    assert pair_rules(B, 0.41, 0.0) != []
    assert all(r["support"] >= 0.6 for r in pair_rules(B, 0.41, 0.0))


def test_min_confidence_is_inclusive():
    rules = pair_rules(B, 0.0, 0.75)
    assert rule(rules, "milk", "bread") is not None
    assert rule(rules, "milk", "eggs") is None           # 2/4 = 0.5
    assert all(r["confidence"] >= 0.75 for r in rules)


def test_duplicates_inside_a_basket_count_once_and_no_self_rules():
    rules = pair_rules([["a", "a", "b"], ["a", "b", "b"], ["a"]], 0.1, 0.0)
    assert all(r["lhs"] != r["rhs"] for r in rules)
    r = rule(rules, "a", "b")
    assert r["support"] == round(2 / 3, 4) and r["confidence"] == round(2 / 3, 4)
    assert r["lift"] == 1.0


def test_empty_baskets_count_in_denominator():
    base = pair_rules([["a", "b"], ["a", "b"]], 0.0, 0.0)
    assert rule(base, "a", "b")["support"] == 1.0
    padded = pair_rules([["a", "b"], ["a", "b"], [], []], 0.0, 0.0)
    assert rule(padded, "a", "b")["support"] == 0.5
    assert rule(padded, "a", "b")["lift"] == 2.0
    assert pair_rules([], 0.1, 0.1) == []
    assert pair_rules([[], ["a"]], 0.0, 0.0) == []


def test_ordering_confidence_support_then_names():
    rules = pair_rules(B, 0.2, 0.0)
    keys = [(-r["confidence"], -r["support"], r["lhs"], r["rhs"]) for r in rules]
    assert keys == sorted(keys)
    assert (rules[0]["lhs"], rules[0]["rhs"]) == ("butter", "bread")


def test_ties_sorted_by_names():
    rules = pair_rules([["x", "y"], ["x", "y"], ["p", "q"], ["p", "q"]], 0.1, 0.0)
    assert [(r["lhs"], r["rhs"]) for r in rules] == [("p", "q"), ("q", "p"), ("x", "y"), ("y", "x")]


def test_recommend_basic():
    rules = pair_rules(B, 0.2, 0.0)
    assert recommend(rules, ["eggs"], 3) == ["milk", "bread"]
    assert recommend(rules, ["eggs"], 1) == ["milk"]
    assert recommend(rules, ["butter"], 1) == ["bread"]
    assert recommend(rules, [], 5) == []
    assert recommend(rules, ["unknown"], 5) == []


def test_recommend_excludes_cart_uses_max_confidence_and_name_ties():
    rules = [
        {"lhs": "a", "rhs": "x", "support": 0.1, "confidence": 0.5, "lift": 1.0},
        {"lhs": "b", "rhs": "x", "support": 0.1, "confidence": 0.9, "lift": 1.0},
        {"lhs": "a", "rhs": "y", "support": 0.1, "confidence": 0.7, "lift": 1.0},
        {"lhs": "a", "rhs": "b", "support": 0.1, "confidence": 0.99, "lift": 1.0},
        {"lhs": "b", "rhs": "m", "support": 0.1, "confidence": 0.7, "lift": 1.0},
    ]
    assert recommend(rules, ["a"], 10) == ["b", "y", "x"]
    assert recommend(rules, ["a", "b"], 10) == ["x", "m", "y"]
    assert recommend(rules, ["a", "b"], 2) == ["x", "m"]
    assert recommend(rules, ["a"], 0) == []


def test_validation():
    with pytest.raises(ValueError):
        pair_rules(B, 1.5, 0.1)
    with pytest.raises(ValueError):
        pair_rules(B, 0.1, -0.1)
    with pytest.raises(ValueError):
        recommend([], ["a"], -1)
