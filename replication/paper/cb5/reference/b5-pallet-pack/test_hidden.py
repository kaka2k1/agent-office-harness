import copy

import pytest

from palletize import pack, utilisation_pct, heaviest_pallet


def item(i, w, v=0):
    return {"id": i, "weight": w, "volume": v}


def test_exact_fit_is_allowed():
    items = [item("A", 60, 10), item("B", 50, 10), item("C", 40, 10), item("D", 30, 10), item("E", 20, 10)]
    out = pack(items, 100, 100)
    assert out == [
        {"items": ["A", "C"], "weight": 100, "volume": 20},
        {"items": ["B", "D", "E"], "weight": 100, "volume": 30},
    ]


def test_ties_in_weight_broken_by_id():
    items = [item("b", 10), item("a", 10), item("c", 10)]
    out = pack(items, 20, 100)
    assert [p["items"] for p in out] == [["a", "b"], ["c"]]


def test_first_fit_goes_back_to_first_pallet():
    out = pack([item("c", 4), item("a", 6), item("b", 5)], 10, 100)
    assert [p["items"] for p in out] == [["a", "c"], ["b"]]
    out2 = pack([item("s1", 2), item("big", 9), item("m", 5), item("s2", 2)], 10, 100)
    assert [p["items"] for p in out2] == [["big"], ["m", "s1", "s2"]]


def test_volume_limit_with_exact_fit():
    items = [item("A", 5, 8), item("B", 4, 8), item("C", 3, 2), item("D", 2, 3)]
    out = pack(items, 100, 10)
    assert [p["items"] for p in out] == [["A", "C"], ["B"], ["D"]]
    assert [p["volume"] for p in out] == [10, 8, 3]
    assert [p["weight"] for p in out] == [8, 4, 2]


def test_max_items_cap():
    items = [item("a", 1), item("b", 1), item("c", 1), item("d", 1), item("e", 1)]
    out = pack(items, 100, 100, max_items=2)
    assert [p["items"] for p in out] == [["a", "b"], ["c", "d"], ["e"]]
    out1 = pack(items[:2], 100, 100, max_items=1)
    assert [p["items"] for p in out1] == [["a"], ["b"]]


def test_empty_and_zero_volume():
    assert pack([], 100, 100) == []
    out = pack([item("a", 5, 0), item("b", 5, 0)], 10, 1)
    assert out == [{"items": ["a", "b"], "weight": 10, "volume": 0}]


def test_item_too_heavy_or_too_big_raises():
    with pytest.raises(ValueError):
        pack([item("a", 101, 1)], 100, 100)
    with pytest.raises(ValueError):
        pack([item("a", 1, 101)], 100, 100)
    out = pack([item("a", 100, 100)], 100, 100)
    assert out == [{"items": ["a"], "weight": 100, "volume": 100}]


def test_invalid_items_raise():
    with pytest.raises(ValueError):
        pack([item("a", 1), item("a", 2)], 10, 10)
    with pytest.raises(ValueError):
        pack([item("a", 0)], 10, 10)
    with pytest.raises(ValueError):
        pack([item("a", -3)], 10, 10)
    with pytest.raises(ValueError):
        pack([item("a", 1, -1)], 10, 10)


def test_invalid_limits_raise():
    with pytest.raises(ValueError):
        pack([item("a", 1)], 0, 10)
    with pytest.raises(ValueError):
        pack([item("a", 1)], 10, 0)
    with pytest.raises(ValueError):
        pack([item("a", 1)], 10, 10, max_items=0)


def test_input_not_modified():
    items = [item("b", 5, 2), item("a", 7, 1)]
    snapshot = copy.deepcopy(items)
    pack(items, 10, 10)
    assert items == snapshot


def test_utilisation_pct_floor_and_max():
    assert utilisation_pct({"weight": 100, "volume": 20}, 100, 100) == 100
    assert utilisation_pct({"weight": 33, "volume": 50}, 100, 200) == 33
    assert utilisation_pct({"weight": 2, "volume": 1}, 3, 10) == 66
    assert utilisation_pct({"weight": 10, "volume": 90}, 100, 100) == 90
    assert utilisation_pct({"weight": 0, "volume": 0}, 5, 5) == 0


def test_heaviest_pallet():
    assert heaviest_pallet([]) is None
    pallets = [{"weight": 5}, {"weight": 9}, {"weight": 9}, {"weight": 1}]
    assert heaviest_pallet(pallets) == 1
    assert heaviest_pallet([{"weight": 3}]) == 0
