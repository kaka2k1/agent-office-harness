import copy

import pytest

from pickwave import build_waves, is_oversize, order_lines, order_weight, pick_list, summary


def O(oid, prio, *lines):
    return {"id": oid, "priority": prio,
            "lines": [{"sku": s, "qty": q, "unit_weight_g": w} for s, q, w in lines]}


def test_order_metrics_ignore_nonpositive_qty():
    o = O("A", 1, ("x", 2, 100), ("y", 0, 999), ("z", -3, 50), ("w", 1, 10))
    assert order_lines(o) == 2
    assert order_weight(o) == 210
    assert order_lines(O("E", 1)) == 0 and order_weight(O("E", 1)) == 0


def test_oversize_boundary():
    o = O("A", 1, ("x", 2, 100), ("y", 1, 50))
    assert not is_oversize(o, 2, 250)
    assert is_oversize(o, 1, 250)
    assert is_oversize(o, 2, 249)


def test_next_fit_equal_to_limit_fits():
    orders = [O("A", 1, ("x", 1, 100), ("y", 1, 100)), O("B", 1, ("z", 2, 100), ("w", 1, 100))]
    waves = build_waves(orders, 4, 500)
    assert len(waves) == 1
    assert waves[0] == {"wave": 1, "orders": ["A", "B"], "lines": 4, "weight_g": 500, "oversize": False}


def test_priority_then_id_order():
    orders = [O("A", 3, ("x", 1, 10)), O("C", 1, ("x", 1, 10)), O("B", 1, ("x", 1, 10)), O("D", 2, ("x", 1, 10))]
    waves = build_waves(orders, 1, 1000)
    assert [w["orders"] for w in waves] == [["B"], ["C"], ["D"], ["A"]]
    assert [w["wave"] for w in waves] == [1, 2, 3, 4]


def test_no_backfill_into_old_waves():
    orders = [O("A", 1, ("x", 1, 600)), O("B", 2, ("x", 1, 600)), O("C", 3, ("x", 1, 300))]
    waves = build_waves(orders, 10, 1000)
    # A alone (600+600 > 1000), B+C fit together in wave 2
    assert [w["orders"] for w in waves] == [["A"], ["B", "C"]]
    orders = [O("A", 1, ("x", 1, 600)), O("B", 2, ("x", 1, 600)), O("C", 3, ("x", 1, 900)), O("D", 4, ("x", 1, 100))]
    waves = build_waves(orders, 10, 1000)
    # D must follow C (next-fit) even though wave 1 / wave 2 have room
    assert [w["orders"] for w in waves] == [["A"], ["B"], ["C", "D"]]
    orders = [O("A", 1, ("x", 1, 100)), O("B", 2, ("x", 1, 950)), O("C", 3, ("x", 1, 100))]
    waves = build_waves(orders, 10, 1000)
    # A+B and B+C do not fit; C opens wave 3 and must not go back to A's wave
    assert [w["orders"] for w in waves] == [["A"], ["B"], ["C"]]


def test_oversize_gets_own_wave_and_closes_current():
    orders = [O("A", 1, ("x", 1, 100)), O("B", 2, ("x", 1, 5000)), O("C", 3, ("x", 1, 100)), O("D", 4, ("x", 1, 100))]
    waves = build_waves(orders, 5, 1000)
    assert [w["orders"] for w in waves] == [["A"], ["B"], ["C", "D"]]
    assert [w["oversize"] for w in waves] == [False, True, False]
    assert waves[1] == {"wave": 2, "orders": ["B"], "lines": 1, "weight_g": 5000, "oversize": True}
    assert waves[2]["wave"] == 3 and waves[2]["weight_g"] == 200


def test_oversize_by_lines():
    orders = [O("A", 1, ("a", 1, 1), ("b", 1, 1), ("c", 1, 1)), O("B", 2, ("a", 1, 1))]
    waves = build_waves(orders, 2, 100)
    assert [(w["orders"], w["oversize"]) for w in waves] == [(["A"], True), (["B"], False)]


def test_empty_orders_skipped_and_empty_result():
    assert build_waves([], 3, 100) == []
    orders = [O("A", 1, ("x", 0, 10)), O("B", 1, ("x", 1, 10))]
    waves = build_waves(orders, 3, 100)
    assert [w["orders"] for w in waves] == [["B"]]


def test_validation_errors():
    with pytest.raises(ValueError):
        build_waves([], 0, 100)
    with pytest.raises(ValueError):
        build_waves([], 3, 0)
    with pytest.raises(ValueError):
        build_waves([O("A", 1, ("x", 1, 1)), O("A", 2, ("x", 1, 1))], 3, 100)
    with pytest.raises(ValueError):
        build_waves([O("A", 1, ("x", 0, 1)), O("A", 2, ("x", 1, 1))], 3, 100)


def test_input_not_mutated():
    orders = [O("B", 2, ("x", 1, 10)), O("A", 1, ("x", 1, 10))]
    snap = copy.deepcopy(orders)
    build_waves(orders, 1, 100)
    assert orders == snap


def test_pick_list_and_summary():
    orders = [O("A", 1, ("b", 2, 1), ("a", 1, 1)), O("B", 2, ("b", 3, 1), ("c", 0, 1), ("a", -1, 1))]
    assert pick_list(orders) == [("a", 1), ("b", 5)]
    assert pick_list([]) == []
    waves = build_waves([O("A", 1, ("x", 1, 100)), O("B", 2, ("x", 1, 9000)), O("C", 3, ("x", 1, 5))], 5, 1000)
    assert summary(waves) == {"waves": 3, "orders": 3, "oversize_waves": 1, "max_weight_g": 9000}
    assert summary([]) == {"waves": 0, "orders": 0, "oversize_waves": 0, "max_weight_g": 0}
