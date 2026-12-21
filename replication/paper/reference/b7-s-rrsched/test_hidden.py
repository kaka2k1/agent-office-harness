import pytest

from rrsched import simulate_rr, utilisation


def test_single_process():
    r = simulate_rr([("A", 0, 5)], 2)
    assert r["slices"] == [("A", 0, 5)]
    assert r["finish"] == {"A": 5}
    assert r["turnaround"] == {"A": 5}
    assert r["waiting"] == {"A": 0}
    assert r["avg_waiting"] == 0.0


def test_classic_all_arrive_at_zero():
    procs = [("P1", 0, 5), ("P2", 0, 3), ("P3", 0, 1)]
    r = simulate_rr(procs, 2)
    assert r["slices"] == [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P1", 5, 7), ("P2", 7, 8), ("P1", 8, 9)]
    assert r["finish"] == {"P1": 9, "P2": 8, "P3": 5}
    assert r["turnaround"] == {"P1": 9, "P2": 8, "P3": 5}
    assert r["waiting"] == {"P1": 4, "P2": 5, "P3": 4}
    assert r["avg_waiting"] == pytest.approx(13 / 3)


def test_consecutive_slices_of_same_process_are_merged():
    r = simulate_rr([("A", 0, 7), ("B", 3, 1)], 3)
    # A 0-3, B arrives at 3 and goes first (3-4); then A is alone: 4-7 and 7-8 merge into one slice
    assert r["slices"] == [("A", 0, 3), ("B", 3, 4), ("A", 4, 8)]
    r = simulate_rr([("A", 0, 7)], 3)
    assert r["slices"] == [("A", 0, 7)]
    r = simulate_rr([("A", 0, 6), ("B", 20, 2)], 2)
    assert r["slices"] == [("A", 0, 6), ("B", 20, 22)]


def test_arrival_at_slice_end_is_queued_before_preempted_process():
    # A runs 0-2 (quantum). B arrives exactly at 2: B must be ahead of A in the queue.
    r = simulate_rr([("A", 0, 4), ("B", 2, 2)], 2)
    assert r["slices"] == [("A", 0, 2), ("B", 2, 4), ("A", 4, 6)]
    assert r["finish"] == {"A": 6, "B": 4}


def test_arrival_during_slice_also_goes_before_preempted():
    r = simulate_rr([("A", 0, 6), ("B", 1, 2), ("C", 3, 1)], 4)
    # A 0-4; B (arr 1) and C (arr 3) are queued before A is re-queued: B 4-6, C 6-7, A 7-9
    assert r["slices"] == [("A", 0, 4), ("B", 4, 6), ("C", 6, 7), ("A", 7, 9)]
    assert r["waiting"] == {"A": 3, "B": 3, "C": 3}


def test_simultaneous_arrivals_keep_input_order():
    r = simulate_rr([("X", 2, 1), ("Y", 2, 1), ("Z", 2, 1)], 5)
    assert [s[0] for s in r["slices"]] == ["X", "Y", "Z"]
    r = simulate_rr([("Z", 2, 1), ("Y", 2, 1), ("X", 2, 1)], 5)
    assert [s[0] for s in r["slices"]] == ["Z", "Y", "X"]


def test_input_order_irrelevant_for_distinct_arrivals():
    a = simulate_rr([("A", 0, 3), ("B", 1, 2), ("C", 2, 4)], 2)
    b = simulate_rr([("C", 2, 4), ("A", 0, 3), ("B", 1, 2)], 2)
    assert a["slices"] == b["slices"] and a["finish"] == b["finish"]


def test_idle_gap_before_late_arrival():
    r = simulate_rr([("A", 0, 2), ("B", 10, 3)], 2)
    assert r["slices"] == [("A", 0, 2), ("B", 10, 13)]
    assert r["finish"] == {"A": 2, "B": 13}
    assert r["waiting"] == {"A": 0, "B": 0}


def test_first_arrival_after_zero():
    r = simulate_rr([("A", 5, 3)], 2)
    assert r["slices"] == [("A", 5, 8)]
    assert r["finish"] == {"A": 8}
    assert r["turnaround"] == {"A": 3}


def test_waiting_equals_turnaround_minus_burst():
    procs = [("a", 0, 8), ("b", 1, 4), ("c", 2, 9), ("d", 3, 5)]
    r = simulate_rr(procs, 3)
    for pid, arr, burst in procs:
        assert r["turnaround"][pid] == r["finish"][pid] - arr
        assert r["waiting"][pid] == r["turnaround"][pid] - burst
    assert r["finish"] == {"a": 23, "b": 16, "c": 26, "d": 21}
    assert [p for p, _, _ in r["slices"]] == ["a", "b", "c", "d", "a", "b", "c", "d", "a", "c"]
    total = sum(e - s for _, s, e in r["slices"])
    assert total == 26


def test_slices_are_contiguous_or_idle_and_bounded_by_quantum():
    procs = [("a", 0, 8), ("b", 1, 4), ("c", 2, 9), ("d", 3, 5)]
    r = simulate_rr(procs, 3)
    for (p1, s1, e1), (p2, s2, e2) in zip(r["slices"], r["slices"][1:]):
        assert e1 == s2 and p1 != p2


def test_empty_input():
    r = simulate_rr([], 3)
    assert r == {"slices": [], "finish": {}, "turnaround": {}, "waiting": {}, "avg_waiting": 0.0}
    assert utilisation(r, []) == 0.0


def test_validation():
    with pytest.raises(ValueError):
        simulate_rr([("A", 0, 1)], 0)
    with pytest.raises(ValueError):
        simulate_rr([("A", 0, 1)], -2)
    with pytest.raises(ValueError):
        simulate_rr([("A", 0, 0)], 2)
    with pytest.raises(ValueError):
        simulate_rr([("A", -1, 3)], 2)
    with pytest.raises(ValueError):
        simulate_rr([("A", 0, 3), ("A", 1, 2)], 2)


def test_utilisation():
    procs = [("A", 0, 2), ("B", 10, 3)]
    r = simulate_rr(procs, 2)
    assert utilisation(r, procs) == pytest.approx(5 / 13)
    procs = [("A", 4, 6)]
    assert utilisation(simulate_rr(procs, 3), procs) == pytest.approx(1.0)
