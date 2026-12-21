import pytest

from binpack import lower_bound, pack, utilization


def test_basic_ffd():
    r = pack([("a", 5), ("b", 4), ("c", 3), ("d", 3), ("e", 1)], 8)
    # sorted desc: a5 b4 c3 d3 e1 -> [a,c] [b,d,e]
    assert r["bins"] == [["a", "c"], ["b", "d", "e"]]
    assert r["loads"] == [8, 8]
    assert r["rejected"] == []


def test_exact_fit_allowed():
    r = pack([("x", 10), ("y", 10)], 10)
    assert r["bins"] == [["x"], ["y"]] and r["loads"] == [10, 10]
    r = pack([("x", 6), ("y", 4)], 10)
    assert r["bins"] == [["x", "y"]]


def test_ties_keep_input_order():
    r = pack([("a", 3), ("b", 3), ("c", 3), ("d", 3)], 6)
    assert r["bins"] == [["a", "b"], ["c", "d"]]
    r = pack([("p", 2), ("q", 7), ("r", 2), ("s", 7)], 9)
    assert r["bins"] == [["q", "p"], ["s", "r"]]


def test_oversized_items_rejected_in_input_order():
    r = pack([("big1", 12), ("a", 4), ("big2", 11), ("b", 6)], 10)
    assert r["rejected"] == ["big1", "big2"]
    assert r["bins"] == [["b", "a"]] and r["loads"] == [10]


def test_empty_and_all_rejected():
    assert pack([], 10) == {"bins": [], "loads": [], "rejected": []}
    r = pack([("a", 11)], 10)
    assert r == {"bins": [], "loads": [], "rejected": ["a"]}


def test_ffd_vs_bfd_differ():
    items = [("i0", 8), ("i1", 4), ("i2", 5), ("i3", 1)]
    f = pack(items, 10)
    assert f["bins"] == [["i0", "i3"], ["i2", "i1"]] and f["loads"] == [9, 9]
    assert pack(items, 10, strategy="ffd") == f
    b = pack(items, 10, strategy="bfd")
    assert b["bins"] == [["i0"], ["i2", "i1", "i3"]] and b["loads"] == [8, 10]


def test_bfd_ties_use_lowest_bin():
    r = pack([("a", 6), ("b", 6), ("c", 2)], 10, strategy="bfd")
    assert r["bins"] == [["a", "c"], ["b"]]


def test_validation():
    for bad in (0, -3, True, 2.5):
        with pytest.raises(ValueError):
            pack([("a", 1)], bad)
    for size in (0, -1, 1.5, True):
        with pytest.raises(ValueError):
            pack([("a", size)], 10)
    with pytest.raises(ValueError):
        pack([("a", 1), ("a", 2)], 10)
    with pytest.raises(ValueError):
        pack([("a", 1)], 10, strategy="nf")


def test_lower_bound():
    assert lower_bound([("a", 5), ("b", 5), ("c", 1)], 10) == 2
    assert lower_bound([("a", 5), ("b", 5)], 10) == 1
    assert lower_bound([], 10) == 0
    assert lower_bound([("big", 50), ("a", 3)], 10) == 1  # oversized ignored


def test_utilization():
    r = pack([("a", 5), ("b", 4), ("c", 3), ("d", 3), ("e", 1)], 8)
    assert utilization(r, 8) == 1.0
    r = pack([("a", 6), ("b", 6)], 10)
    assert utilization(r, 10) == pytest.approx(0.6)
    assert utilization(pack([], 10), 10) == 0.0


def test_input_not_mutated_and_tuples_or_lists():
    items = [["a", 4], ["b", 9]]
    snapshot = [list(x) for x in items]
    r = pack(items, 10)
    assert items == snapshot
    assert r["bins"] == [["b"], ["a"]]
