import pytest

from recall import affected_lots, build_children, generations, recall_scope, root_lots

P = [
    {"output": "M1", "inputs": ["R1", "R2"]},
    {"output": "M2", "inputs": ["R2", "R3"]},
    {"output": "F1", "inputs": ["M1"]},
    {"output": "F2", "inputs": ["M1", "M2"]},
    {"output": "F3", "inputs": ["M2"]},
    {"output": "G1", "inputs": ["F1", "F3"]},
]

DIAMOND = [
    {"output": "Y", "inputs": ["X"]},
    {"output": "Z", "inputs": ["X", "Y"]},
]


def test_build_children_has_all_lots():
    ch = build_children(P)
    assert ch["R2"] == {"M1", "M2"}
    assert ch["M1"] == {"F1", "F2"}
    assert ch["G1"] == set()
    assert ch["R3"] == {"M2"}
    assert set(ch) == {"R1", "R2", "R3", "M1", "M2", "F1", "F2", "F3", "G1"}
    assert build_children([]) == {}


def test_build_children_errors():
    with pytest.raises(ValueError):
        build_children([{"output": "A", "inputs": ["X"]}, {"output": "A", "inputs": ["Y"]}])
    with pytest.raises(ValueError):
        build_children([{"output": "A", "inputs": ["B"]}, {"output": "B", "inputs": ["A"]}])
    with pytest.raises(ValueError):
        build_children([{"output": "A", "inputs": ["A"]}])
    # a cycle that is unrelated to the bad lot still invalidates the data
    bad = P + [{"output": "C1", "inputs": ["C2"]}, {"output": "C2", "inputs": ["C1"]}]
    with pytest.raises(ValueError):
        generations(bad, ["R1"])


def test_contamination_flows_downstream_only():
    assert generations(P, ["R1"]) == {"R1": 0, "M1": 1, "F1": 2, "F2": 2, "G1": 3}
    assert affected_lots(P, ["R1"]) == ["F1", "F2", "G1", "M1", "R1"]
    # siblings R2, M2, F3 and ancestors are untouched
    assert affected_lots(P, ["F2"]) == ["F2"]
    assert affected_lots(P, ["M2"]) == ["F2", "F3", "G1", "M2"]


def test_generations_shortest_path():
    assert generations(DIAMOND, ["X"]) == {"X": 0, "Y": 1, "Z": 1}


def test_bad_lot_that_is_also_downstream_stays_zero():
    assert generations(DIAMOND, ["X", "Z"]) == {"X": 0, "Y": 1, "Z": 0}
    assert generations(DIAMOND, ["Z", "X"]) == {"X": 0, "Y": 1, "Z": 0}
    assert generations(P, ["R1", "M1"]) == {"R1": 0, "M1": 0, "F1": 1, "F2": 1, "G1": 2}


def test_multiple_bad_lots_and_unknown_lot():
    assert generations(P, ["R3", "R1"]) == {"R1": 0, "R3": 0, "M1": 1, "M2": 1, "F1": 2, "F2": 2, "F3": 2, "G1": 3}
    assert generations(P, ["ZZ"]) == {"ZZ": 0}
    assert generations(P, []) == {}
    assert generations(P, ["R1", "R1"]) == generations(P, ["R1"])


def test_root_lots():
    assert root_lots(P, "G1") == ["R1", "R2", "R3"]
    assert root_lots(P, "F3") == ["R2", "R3"]
    assert root_lots(P, "R1") == ["R1"]
    assert root_lots(P, "unknown") == ["unknown"]
    assert root_lots(DIAMOND, "Z") == ["X"]
    with pytest.raises(ValueError):
        root_lots([{"output": "A", "inputs": ["A"]}], "A")


SHIP = [
    {"customer": "c1", "lot": "F1", "qty": 5},
    {"customer": "c1", "lot": "F2", "qty": 3},
    {"customer": "c2", "lot": "F3", "qty": 9},
    {"customer": "c3", "lot": "G1", "qty": 4, "returned": True},
    {"customer": "c2", "lot": "M1", "qty": 2},
    {"customer": "c4", "lot": "F1", "qty": 0},
    {"customer": "c1", "lot": "R1", "qty": 1},
    {"customer": "c5", "lot": "G1", "qty": 6, "returned": False},
]


def test_recall_scope_accumulates_and_skips_returned_and_zero():
    r = recall_scope(P, SHIP, ["R1"])
    assert r["lots"] == ["F1", "F2", "G1", "M1", "R1"]
    assert r["customers"] == {"c1": 9, "c2": 2, "c5": 6}
    assert r["shipments"] == 5
    assert r["max_generation"] == 3
    assert list(r["customers"]) == ["c1", "c2", "c5"]


def test_recall_scope_other_bad_lot():
    r = recall_scope(P, SHIP, ["R3"])
    assert r["lots"] == ["F2", "F3", "G1", "M2", "R3"]
    assert r["customers"] == {"c1": 3, "c2": 9, "c5": 6}
    assert r["shipments"] == 3


def test_recall_scope_empty_cases():
    r = recall_scope(P, SHIP, [])
    assert r == {"lots": [], "customers": {}, "shipments": 0, "max_generation": 0}
    r = recall_scope(P, [], ["R1"])
    assert r["customers"] == {} and r["shipments"] == 0 and r["max_generation"] == 3
    r = recall_scope([], [{"customer": "c", "lot": "L9", "qty": 2}], ["L9"])
    assert r == {"lots": ["L9"], "customers": {"c": 2}, "shipments": 1, "max_generation": 0}


def test_recall_scope_validation():
    with pytest.raises(ValueError):
        recall_scope(P, [{"customer": "c", "lot": "zz", "qty": -1}], ["R1"])
    with pytest.raises(ValueError):
        recall_scope([{"output": "A", "inputs": ["A"]}], [], ["A"])
