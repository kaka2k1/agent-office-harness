import pytest

from wrr import Balancer


def test_classic_smooth_sequence():
    b = Balancer({"a": 5, "b": 1, "c": 1})
    assert b.picks(7) == ["a", "a", "b", "a", "c", "a", "a"]
    # a full cycle returns to the initial state
    assert b.snapshot() == {"a": 0, "b": 0, "c": 0}
    assert b.picks(7) == ["a", "a", "b", "a", "c", "a", "a"]


def test_ties_go_to_earliest_inserted():
    b = Balancer({"a": 2, "b": 2})
    assert b.picks(6) == ["a", "b", "a", "b", "a", "b"]
    b = Balancer({"x": 1, "y": 1, "z": 1})
    assert b.picks(6) == ["x", "y", "z", "x", "y", "z"]
    b = Balancer({"z": 1, "a": 1})
    assert b.picks(2) == ["z", "a"]               # insertion order, not alphabetical


def test_proportions_over_a_cycle():
    b = Balancer({"a": 3, "b": 1, "c": 1})
    b.picks(50)
    assert b.counts == {"a": 30, "b": 10, "c": 10}


def test_zero_weight_never_picked():
    b = Balancer({"a": 1, "b": 0, "c": 2})
    got = b.picks(6)
    assert got == ["c", "a", "c", "c", "a", "c"]
    assert b.counts["b"] == 0


def test_mark_down_excludes_and_resets_current():
    b = Balancer({"a": 3, "b": 1, "c": 1})
    assert b.picks(2) == ["a", "b"]
    b.mark_down("a")
    assert b.snapshot()["a"] == 0
    assert "a" not in b.picks(10)


def test_mark_down_exact_sequence():
    b = Balancer({"a": 3, "b": 1, "c": 1})
    b.picks(5)
    b.mark_down("a")
    assert b.snapshot() == {"a": 0, "b": 0, "c": 0}
    assert b.picks(4) == ["b", "c", "b", "c"]
    b.mark_up("a")
    assert b.picks(5) == ["a", "b", "a", "c", "a"]


def test_mark_up_starts_from_zero():
    b = Balancer({"a": 4, "b": 1})
    b.mark_down("a")
    b.picks(3)
    b.mark_up("a")
    assert b.snapshot()["a"] == 0
    assert b.picks(5).count("a") == 4


def test_all_down_or_zero_raises():
    b = Balancer({"a": 1, "b": 1})
    b.mark_down("a")
    b.mark_down("b")
    with pytest.raises(RuntimeError):
        b.next()
    b.mark_up("b")
    assert b.next() == "b"
    z = Balancer({"a": 0})
    with pytest.raises(RuntimeError):
        z.next()
    assert z.counts == {"a": 0}


def test_set_weight_resets_current_and_changes_share():
    b = Balancer({"a": 1, "b": 1})
    b.picks(3)
    b.set_weight("a", 3)
    assert b.snapshot()["a"] == 0
    c0 = dict(b.counts)
    b.picks(40)
    assert b.counts["a"] - c0["a"] == 30
    b.set_weight("b", 0)
    assert set(b.picks(5)) == {"a"}
    with pytest.raises(ValueError):
        b.set_weight("a", -1)


def test_validation():
    for bad in ({}, None, {"a": -1}, {"a": 1.5}, {"a": True}, [("a", 1)]):
        with pytest.raises(ValueError):
            Balancer(bad)
    b = Balancer({"a": 1})
    for name in ("mark_down", "mark_up"):
        with pytest.raises(KeyError):
            getattr(b, name)("nope")
    with pytest.raises(KeyError):
        b.set_weight("nope", 1)
    with pytest.raises(ValueError):
        b.picks(-1)
    assert b.picks(0) == []


def test_counts_track_picks():
    b = Balancer({"a": 2, "b": 1})
    b.picks(9)
    assert b.counts == {"a": 6, "b": 3}
    assert sum(b.counts.values()) == 9
