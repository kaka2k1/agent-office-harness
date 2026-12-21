import copy

import pytest

from tablejoin import join

CUST = [
    {"id": 1, "name": "An"},
    {"id": 2, "name": "Binh"},
    {"id": 3, "name": "Chi"},
]
ORD = [
    {"id": 1, "total": 10},
    {"id": 1, "total": 20},
    {"id": 3, "total": 5},
    {"id": 9, "total": 99},
]


def test_inner_join_with_duplicates_is_cartesian_in_order():
    r = join(CUST, ORD, "id")
    assert r == [
        {"id": 1, "name": "An", "total": 10},
        {"id": 1, "name": "An", "total": 20},
        {"id": 3, "name": "Chi", "total": 5},
    ]


def test_left_join_keeps_unmatched_left_with_none():
    r = join(CUST, ORD, "id", how="left")
    assert r == [
        {"id": 1, "name": "An", "total": 10},
        {"id": 1, "name": "An", "total": 20},
        {"id": 2, "name": "Binh", "total": None},
        {"id": 3, "name": "Chi", "total": 5},
    ]


def test_right_join_follows_right_order():
    r = join(CUST, ORD, "id", how="right")
    assert r == [
        {"id": 1, "name": "An", "total": 10},
        {"id": 1, "name": "An", "total": 20},
        {"id": 3, "name": "Chi", "total": 5},
        {"id": 9, "name": None, "total": 99},
    ]


def test_outer_join_left_driven_then_unmatched_right():
    r = join(CUST, ORD, "id", how="outer")
    assert r == [
        {"id": 1, "name": "An", "total": 10},
        {"id": 1, "name": "An", "total": 20},
        {"id": 2, "name": "Binh", "total": None},
        {"id": 3, "name": "Chi", "total": 5},
        {"id": 9, "name": None, "total": 99},
    ]


def test_none_keys_never_match():
    left = [{"k": None, "a": 1}, {"k": 1, "a": 2}]
    right = [{"k": None, "b": 10}, {"k": 1, "b": 20}]
    assert join(left, right, "k") == [{"k": 1, "a": 2, "b": 20}]
    out = join(left, right, "k", how="outer")
    assert out == [
        {"k": None, "a": 1, "b": None},
        {"k": 1, "a": 2, "b": 20},
        {"k": None, "a": None, "b": 10},
    ]
    assert join(left, right, "k", how="left")[0] == {"k": None, "a": 1, "b": None}


def test_composite_keys_and_none_in_any_part():
    left = [{"a": 1, "b": "x", "v": 1}, {"a": 1, "b": None, "v": 2}, {"a": 2, "b": "y", "v": 3}]
    right = [{"a": 1, "b": "x", "w": 10}, {"a": 1, "b": None, "w": 20}, {"a": 2, "b": "z", "w": 30}]
    assert join(left, right, ["a", "b"]) == [{"a": 1, "b": "x", "v": 1, "w": 10}]
    out = join(left, right, ("a", "b"), how="left")
    assert [o["w"] for o in out] == [10, None, None]


def test_column_collision_gets_suffixes_but_keys_do_not():
    left = [{"id": 1, "name": "An", "note": "l1"}]
    right = [{"id": 1, "name": "Alpha", "qty": 4}]
    r = join(left, right, "id")
    assert r == [{"id": 1, "name_l": "An", "note": "l1", "name_r": "Alpha", "qty": 4}]
    r2 = join(left, right, "id", suffixes=("_left", "_right"))
    assert r2 == [{"id": 1, "name_left": "An", "note": "l1", "name_right": "Alpha", "qty": 4}]


def test_collision_applies_even_for_unmatched_rows():
    left = [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}]
    right = [{"id": 1, "v": "x"}]
    r = join(left, right, "id", how="outer")
    assert r == [{"id": 1, "v_l": "a", "v_r": "x"}, {"id": 2, "v_l": "b", "v_r": None}]
    r = join(right, left, "id", how="right")
    assert r[1] == {"id": 2, "v_l": None, "v_r": "b"}


def test_columns_missing_from_some_rows_are_none():
    left = [{"id": 1, "a": 1}, {"id": 2}]
    right = [{"id": 1, "b": 5}, {"id": 2, "c": 6}]
    r = join(left, right, "id")
    assert r == [{"id": 1, "a": 1, "b": 5, "c": None}, {"id": 2, "a": None, "b": None, "c": 6}]


def test_empty_tables():
    assert join([], ORD, "id") == []
    assert join(CUST, [], "id") == []
    assert join(CUST, [], "id", how="left") == [dict(c) for c in CUST]
    assert join([], [{"id": 1, "q": 2}], "id", how="outer") == [{"id": 1, "q": 2}]


def test_inputs_not_mutated_and_results_independent():
    l0, r0 = copy.deepcopy(CUST), copy.deepcopy(ORD)
    out = join(CUST, ORD, "id", how="outer")
    out[0]["name"] = "ZZ"
    assert CUST == l0 and ORD == r0


def test_validation():
    with pytest.raises(ValueError):
        join(CUST, ORD, "id", how="cross")
    with pytest.raises(ValueError):
        join(CUST, [{"x": 1}], "id")
    with pytest.raises(ValueError):
        join([{"x": 1}], ORD, "id")
    with pytest.raises(ValueError):
        join(CUST, ORD, [])
