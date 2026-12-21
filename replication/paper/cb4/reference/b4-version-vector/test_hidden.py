import copy

import pytest

from vvector import compare, frontier, increment, merge, merge_replicas, normalize


def test_normalize_drops_zeros_and_copies():
    src = {"a": 1, "b": 0, "c": 3}
    out = normalize(src)
    assert out == {"a": 1, "c": 3}
    assert src == {"a": 1, "b": 0, "c": 3}
    assert out is not src
    assert normalize({}) == {}


@pytest.mark.parametrize("bad", [{"a": -1}, {"a": 1.5}, {"a": "2"}, {"a": True}, {"a": None}])
def test_invalid_counters_rejected(bad):
    with pytest.raises(ValueError):
        normalize(bad)
    with pytest.raises(ValueError):
        compare(bad, {})
    with pytest.raises(ValueError):
        merge({}, bad)


def test_increment_returns_new_dict():
    base = {"a": 1}
    out = increment(base, "a")
    assert out == {"a": 2}
    assert base == {"a": 1}
    assert increment(base, "b") == {"a": 1, "b": 1}
    assert base == {"a": 1}
    assert increment({"x": 0}, "y") == {"y": 1}
    assert increment({}, "n") == {"n": 1}


def test_compare_basic_orders():
    assert compare({"a": 1}, {"a": 1}) == "equal"
    assert compare({"a": 1}, {"a": 2}) == "before"
    assert compare({"a": 3, "b": 1}, {"a": 2, "b": 1}) == "after"
    assert compare({}, {}) == "equal"
    assert compare({}, {"a": 1}) == "before"
    assert compare({"a": 1}, {}) == "after"


def test_compare_missing_equals_zero():
    assert compare({"a": 1}, {"a": 1, "b": 0}) == "equal"
    assert compare({"a": 1, "b": 0}, {"a": 1}) == "equal"
    assert compare({"b": 0}, {}) == "equal"


def test_compare_node_only_on_one_side():
    assert compare({"a": 1}, {"a": 1, "b": 1}) == "before"
    assert compare({"a": 1, "b": 1}, {"a": 1}) == "after"
    assert compare({"a": 1}, {"b": 1}) == "concurrent"
    assert compare({"a": 2}, {"a": 1, "b": 1}) == "concurrent"
    assert compare({"a": 1, "b": 1}, {"a": 2}) == "concurrent"


def test_merge():
    assert merge({"a": 1, "b": 4}, {"a": 3, "c": 2}) == {"a": 3, "b": 4, "c": 2}
    assert merge({"a": 1, "z": 0}, {}) == {"a": 1}
    a = {"a": 1}
    b = {"b": 1}
    merge(a, b)
    assert a == {"a": 1} and b == {"b": 1}


def test_frontier():
    vs = [{"a": 1}, {"a": 2}, {"b": 1}, {"a": 2, "c": 0}, {"a": 1, "b": 1}]
    assert frontier(vs) == [{"a": 2}, {"a": 1, "b": 1}]
    assert frontier([]) == []
    assert frontier([{"a": 1}, {"b": 1}]) == [{"a": 1}, {"b": 1}]


def test_frontier_keeps_first_of_equal_vectors():
    vs = [{"x": 2}, {"y": 1}, {"x": 2, "y": 0}, {"y": 1}]
    out = frontier(vs)
    assert out == [{"x": 2}, {"y": 1}]
    assert frontier([{"a": 0}, {}]) == [{}]


def test_merge_replicas_dominating_side_wins():
    local = {"k": {"vv": {"a": 1}, "values": ["old"]}}
    remote = {"k": {"vv": {"a": 2}, "values": ["new"]}}
    assert merge_replicas(local, remote) == {"k": {"vv": {"a": 2}, "values": ["new"]}}
    assert merge_replicas(remote, local) == {"k": {"vv": {"a": 2}, "values": ["new"]}}


def test_merge_replicas_concurrent_union_sorted_dedup():
    local = {"k": {"vv": {"a": 2}, "values": ["pear", "apple"]}}
    remote = {"k": {"vv": {"b": 1, "a": 1}, "values": ["fig", "apple"]}}
    out = merge_replicas(local, remote)
    assert out == {"k": {"vv": {"a": 2, "b": 1}, "values": ["apple", "fig", "pear"]}}


def test_merge_replicas_equal_vectors_union_values():
    local = {"k": {"vv": {"a": 1, "b": 0}, "values": ["x"]}}
    remote = {"k": {"vv": {"a": 1}, "values": ["x", "w"]}}
    assert merge_replicas(local, remote) == {"k": {"vv": {"a": 1}, "values": ["w", "x"]}}


def test_merge_replicas_one_sided_keys_and_independence():
    local = {"only_l": {"vv": {"a": 1, "z": 0}, "values": ["l"]}}
    remote = {"only_r": {"vv": {"b": 1}, "values": ["r"]}}
    snapshot = copy.deepcopy((local, remote))
    out = merge_replicas(local, remote)
    assert out == {"only_l": {"vv": {"a": 1}, "values": ["l"]}, "only_r": {"vv": {"b": 1}, "values": ["r"]}}
    out["only_l"]["values"].append("mutated")
    out["only_r"]["vv"]["b"] = 99
    assert (local, remote) == snapshot
    assert merge_replicas({}, {}) == {}


def test_merge_replicas_winner_is_copied():
    local = {"k": {"vv": {"a": 2}, "values": ["x"]}}
    remote = {"k": {"vv": {"a": 1}, "values": ["y"]}}
    out = merge_replicas(local, remote)
    out["k"]["values"].append("z")
    assert local["k"]["values"] == ["x"]
