import random

import pytest

from bstmap import BSTMap

KEYS = [50, 30, 70, 20, 40, 60, 80, 35, 45, 65]


def build():
    t = BSTMap()
    for k in KEYS:
        t.insert(k, "v%d" % k)
    return t


def test_insert_get_contains_len_replace():
    t = build()
    assert len(t) == 10
    assert t.get(40) == "v40" and t.get(41) is None and t.get(41, "d") == "d"
    assert 65 in t and 66 not in t
    t.insert(40, "new")
    assert len(t) == 10 and t.get(40) == "new"
    assert BSTMap().get(1) is None and len(BSTMap()) == 0


def test_constructor_items_later_wins():
    t = BSTMap([(3, "a"), (1, "b"), (3, "c")])
    assert t.items() == [(1, "b"), (3, "c")] and len(t) == 2


def test_items_keys_sorted_and_min_max():
    t = build()
    assert t.keys() == sorted(KEYS)
    assert t.items()[0] == (20, "v20") and t.items()[-1] == (80, "v80")
    assert t.min_key() == 20 and t.max_key() == 80
    e = BSTMap()
    assert e.items() == [] and e.keys() == []
    with pytest.raises(KeyError):
        e.min_key()
    with pytest.raises(KeyError):
        e.max_key()


def test_floor_ceiling_lower_higher():
    t = build()
    assert t.floor(40) == 40 and t.floor(41) == 40 and t.floor(19) is None and t.floor(1000) == 80
    assert t.ceiling(40) == 40 and t.ceiling(41) == 45 and t.ceiling(81) is None and t.ceiling(-5) == 20
    assert t.lower(40) == 35 and t.lower(41) == 40 and t.lower(20) is None and t.lower(1000) == 80
    assert t.higher(40) == 45 and t.higher(39) == 40 and t.higher(80) is None and t.higher(-5) == 20
    e = BSTMap()
    assert e.floor(1) is None and e.ceiling(1) is None and e.lower(1) is None and e.higher(1) is None


def test_rank_counts_strictly_smaller_and_select():
    t = build()
    assert t.rank(20) == 0 and t.rank(21) == 1 and t.rank(50) == 5 and t.rank(51) == 6
    assert t.rank(80) == 9 and t.rank(81) == 10 and t.rank(0) == 0
    assert [t.select(i) for i in range(10)] == sorted(KEYS)
    for bad in (-1, 10, 99):
        with pytest.raises(IndexError):
            t.select(bad)
    with pytest.raises(IndexError):
        BSTMap().select(0)
    for k in KEYS:
        assert t.select(t.rank(k)) == k


def test_range_items_inclusive_and_open_ended():
    t = build()
    assert t.range_items(30, 60) == [(30, "v30"), (35, "v35"), (40, "v40"), (45, "v45"), (50, "v50"), (60, "v60")]
    assert t.range_items(31, 59) == [(35, "v35"), (40, "v40"), (45, "v45"), (50, "v50")]
    assert [k for k, _ in t.range_items(65, None)] == [65, 70, 80]
    assert [k for k, _ in t.range_items(None, 30)] == [20, 30]
    assert [k for k, _ in t.range_items()] == sorted(KEYS)
    assert t.range_items(41, 44) == [] and t.range_items(60, 30) == [] and t.range_items(100, 200) == []
    assert t.range_items(45, 45) == [(45, "v45")]


def test_delete_leaf_one_child_two_children_root():
    t = build()
    assert t.delete(20) is True                      # leaf
    assert t.keys() == [30, 35, 40, 45, 50, 60, 65, 70, 80] and len(t) == 9
    assert t.delete(60) is True                      # only a right child (65)
    assert 60 not in t and 65 in t and len(t) == 8
    assert t.delete(30) is True                      # two children
    assert t.keys() == [35, 40, 45, 50, 65, 70, 80]
    assert t.delete(50) is True                      # root with two children
    assert t.keys() == [35, 40, 45, 65, 70, 80] and t.get(65) == "v65" and t.get(45) == "v45"
    assert t.delete(50) is False and t.delete(999) is False
    assert len(t) == 6 and t.rank(65) == 3 and t.select(0) == 35 and t.select(5) == 80


def test_delete_down_to_empty_and_reuse():
    t = BSTMap([(2, "b"), (1, "a"), (3, "c")])
    for k in (2, 1, 3):
        assert t.delete(k) is True
    assert len(t) == 0 and t.items() == [] and t.height() == 0
    assert t.delete(2) is False
    t.insert(9, "z")
    assert t.items() == [(9, "z")] and t.height() == 1


def test_height():
    assert BSTMap().height() == 0
    assert BSTMap([(1, 1)]).height() == 1
    assert build().height() == 4
    assert BSTMap([(1, 0), (2, 0), (3, 0)]).height() == 3
    assert BSTMap([(2, 0), (1, 0), (3, 0)]).height() == 2


def test_string_keys():
    t = BSTMap([("pear", 1), ("apple", 2), ("zebra", 3), ("mango", 4)])
    assert t.keys() == ["apple", "mango", "pear", "zebra"]
    assert t.floor("n") == "mango" and t.ceiling("n") == "pear" and t.rank("pear") == 2
    assert t.range_items("b", "pz") == [("mango", 4), ("pear", 1)]


def test_degenerate_chain_no_recursion_error():
    n = 1500
    t = BSTMap()
    for i in range(n):
        t.insert(i, i * 2)
    assert len(t) == n and t.height() == n
    assert t.get(n - 1) == 2 * (n - 1) and (n - 1) in t
    assert t.keys() == list(range(n))
    assert t.min_key() == 0 and t.max_key() == n - 1
    assert t.rank(n - 1) == n - 1 and t.select(n - 1) == n - 1 and t.floor(10 ** 6) == n - 1
    assert len(t.range_items(10, 20)) == 11
    assert t.delete(0) is True and t.delete(n - 1) is True and t.delete(700) is True
    assert len(t) == n - 3 and t.select(0) == 1
    d = BSTMap()
    for i in range(n, 0, -1):
        d.insert(i, None)
    assert d.height() == n and d.select(0) == 1 and d.keys() == list(range(1, n + 1))


def test_random_against_sorted_list_model():
    rng = random.Random(7)
    t = BSTMap()
    model = {}
    for step in range(1500):
        k = rng.randint(0, 120)
        op = rng.choice(["ins", "ins", "del", "q"])
        if op == "ins":
            t.insert(k, step)
            model[k] = step
        elif op == "del":
            assert t.delete(k) == (k in model)
            model.pop(k, None)
        else:
            ks = sorted(model)
            assert t.rank(k) == sum(1 for x in ks if x < k)
            assert t.floor(k) == max((x for x in ks if x <= k), default=None)
            assert t.higher(k) == min((x for x in ks if x > k), default=None)
        assert len(t) == len(model)
    assert t.items() == sorted(model.items())
    ks = sorted(model)
    assert [t.select(i) for i in range(len(ks))] == ks
    lo, hi = 30, 90
    assert t.range_items(lo, hi) == [(k, model[k]) for k in ks if lo <= k <= hi]
