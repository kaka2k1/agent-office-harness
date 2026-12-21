import random

import pytest

from rangetree import RangeTree


class Brute:
    def __init__(self, vals):
        self.a = list(vals)

    def add(self, l, r, v):
        for i in range(l, r):
            self.a[i] += v

    def assign(self, l, r, v):
        for i in range(l, r):
            self.a[i] = v

    def first_at_least(self, x, start=0):
        for i in range(start, len(self.a)):
            if self.a[i] >= x:
                return i
        return -1


def test_basic_queries_half_open():
    t = RangeTree([5, 3, 8, 1, 9, 2])
    assert len(t) == 6
    assert t.sum(0, 6) == 28
    assert t.sum(1, 4) == 12          # 3 + 8 + 1, index 4 excluded
    assert t.min(0, 6) == 1 and t.max(0, 6) == 9
    assert t.min(0, 3) == 3 and t.max(3, 6) == 9
    assert t.get(2) == 8 and t.get(5) == 2


def test_empty_ranges():
    t = RangeTree([1, 2, 3])
    assert t.sum(2, 2) == 0 and t.sum(0, 0) == 0 and t.sum(3, 3) == 0
    with pytest.raises(ValueError):
        t.min(1, 1)
    with pytest.raises(ValueError):
        t.max(3, 3)
    t.add(1, 1, 100)
    t.assign(2, 2, 100)
    assert t.sum(0, 3) == 6


def test_range_add_and_assign():
    t = RangeTree([1, 1, 1, 1, 1])
    t.add(1, 4, 10)
    assert [t.get(i) for i in range(5)] == [1, 11, 11, 11, 1]
    t.assign(2, 5, 7)
    assert [t.get(i) for i in range(5)] == [1, 11, 7, 7, 7]
    t.add(0, 5, -2)
    assert [t.get(i) for i in range(5)] == [-1, 9, 5, 5, 5]
    assert t.sum(0, 5) == 23 and t.min(0, 5) == -1 and t.max(0, 5) == 9


def test_add_after_assign_and_assign_after_add_compose():
    t = RangeTree([0] * 8)
    t.add(0, 8, 5)
    t.assign(2, 6, 1)
    t.add(0, 4, 3)       # [8,8,4,4,1,1,5,5]
    assert [t.get(i) for i in range(8)] == [8, 8, 4, 4, 1, 1, 5, 5]
    t.assign(0, 8, 2)
    t.add(3, 5, 1)
    assert [t.get(i) for i in range(8)] == [2, 2, 2, 3, 3, 2, 2, 2]
    assert t.sum(0, 8) == 18


def test_negative_values_and_single_element():
    t = RangeTree([-4])
    assert t.sum(0, 1) == -4 and t.min(0, 1) == -4 and t.max(0, 1) == -4
    t.add(0, 1, 10)
    assert t.get(0) == 6
    t.assign(0, 1, -9)
    assert t.max(0, 1) == -9


def test_empty_tree():
    t = RangeTree([])
    assert len(t) == 0
    assert t.sum(0, 0) == 0
    with pytest.raises(IndexError):
        t.sum(0, 1)
    with pytest.raises(ValueError):
        t.min(0, 0)
    assert t.first_at_least(0) == -1


@pytest.mark.parametrize("l,r", [(-1, 2), (0, 7), (3, 2), (7, 7), (-3, -1), (0, 100)])
def test_bad_ranges_raise_index_error(l, r):
    t = RangeTree([1, 2, 3, 4, 5, 6])
    for op in (t.sum, t.min, t.max):
        with pytest.raises(IndexError):
            op(l, r)
    with pytest.raises(IndexError):
        t.add(l, r, 1)
    with pytest.raises(IndexError):
        t.assign(l, r, 1)


def test_get_bounds():
    t = RangeTree([1, 2])
    for i in (-1, 2, 5):
        with pytest.raises(IndexError):
            t.get(i)


def test_input_list_is_copied():
    src = [1, 2, 3]
    t = RangeTree(src)
    t.add(0, 3, 5)
    assert src == [1, 2, 3]
    src[0] = 100
    assert t.get(0) == 6


def test_first_at_least():
    t = RangeTree([1, 4, 2, 7, 3, 9])
    assert t.first_at_least(4) == 1
    assert t.first_at_least(5) == 3
    assert t.first_at_least(5, 4) == 5
    assert t.first_at_least(10) == -1
    assert t.first_at_least(-100) == 0
    assert t.first_at_least(1, 6) == -1
    assert t.first_at_least(0, 3) == 3
    t.assign(0, 6, 0)
    assert t.first_at_least(1) == -1
    t.add(4, 5, 8)
    assert t.first_at_least(1) == 4
    with pytest.raises(IndexError):
        t.first_at_least(0, 7)
    with pytest.raises(IndexError):
        t.first_at_least(0, -1)


def test_random_against_bruteforce():
    rng = random.Random(20240607)
    for n in (1, 2, 3, 7, 16, 33):
        init = [rng.randint(-20, 20) for _ in range(n)]
        t, b = RangeTree(init), Brute(init)
        for _ in range(250):
            l = rng.randint(0, n)
            r = rng.randint(l, n)
            op = rng.choice(["add", "assign", "sum", "min", "max", "find"])
            v = rng.randint(-15, 15)
            if op == "add":
                t.add(l, r, v)
                b.add(l, r, v)
            elif op == "assign":
                t.assign(l, r, v)
                b.assign(l, r, v)
            elif op == "sum":
                assert t.sum(l, r) == sum(b.a[l:r])
            elif op == "min" and l < r:
                assert t.min(l, r) == min(b.a[l:r])
            elif op == "max" and l < r:
                assert t.max(l, r) == max(b.a[l:r])
            elif op == "find":
                assert t.first_at_least(v, l) == b.first_at_least(v, l)
        assert [t.get(i) for i in range(n)] == b.a
