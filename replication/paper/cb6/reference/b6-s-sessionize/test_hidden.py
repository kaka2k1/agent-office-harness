import pytest

from sessions import active_users, peak_concurrency, sessionize, user_stats


def test_basic_split_by_gap():
    ev = [("u1", 0), ("u1", 10), ("u1", 100), ("u2", 5)]
    assert sessionize(ev, 30) == [
        {"user": "u1", "start": 0, "end": 10, "count": 2},
        {"user": "u2", "start": 5, "end": 5, "count": 1},
        {"user": "u1", "start": 100, "end": 100, "count": 1},
    ]


def test_gap_exactly_equal_stays_in_session():
    ev = [("a", 0), ("a", 30), ("a", 61)]
    r = sessionize(ev, 30)
    assert r == [
        {"user": "a", "start": 0, "end": 30, "count": 2},
        {"user": "a", "start": 61, "end": 61, "count": 1},
    ]


def test_unsorted_input_and_duplicates():
    ev = [("a", 50), ("a", 10), ("a", 10), ("a", 20)]
    r = sessionize(ev, 15)
    assert r == [
        {"user": "a", "start": 10, "end": 20, "count": 3},
        {"user": "a", "start": 50, "end": 50, "count": 1},
    ]


def test_sorted_by_start_then_user():
    ev = [("z", 5), ("b", 5), ("m", 1)]
    r = sessionize(ev, 1)
    assert [s["user"] for s in r] == ["m", "b", "z"]


def test_max_duration_splits_long_sessions():
    ev = [("a", t) for t in (0, 10, 20, 30, 40, 50)]
    r = sessionize(ev, 15, max_duration=30)
    assert r == [
        {"user": "a", "start": 0, "end": 30, "count": 4},
        {"user": "a", "start": 40, "end": 50, "count": 2},
    ]


def test_max_duration_zero_and_none():
    ev = [("a", 0), ("a", 0), ("a", 1)]
    assert sessionize(ev, 5, max_duration=0) == [
        {"user": "a", "start": 0, "end": 0, "count": 2},
        {"user": "a", "start": 1, "end": 1, "count": 1},
    ]
    assert len(sessionize([("a", 0), ("a", 1000)], 5, max_duration=None)) == 2
    assert len(sessionize([("a", t) for t in range(0, 1000, 5)], 5)) == 1


def test_empty_and_validation():
    assert sessionize([], 10) == []
    with pytest.raises(ValueError):
        sessionize([("a", 1)], 0)
    with pytest.raises(ValueError):
        sessionize([("a", 1)], -5)
    with pytest.raises(ValueError):
        sessionize([("a", 1)], 5, max_duration=-1)


def test_user_stats():
    ev = [("a", 0), ("a", 10), ("a", 100), ("a", 130), ("b", 7)]
    st = user_stats(sessionize(ev, 40))
    assert st == {
        "a": {"sessions": 2, "total_time": 40, "events": 4},
        "b": {"sessions": 1, "total_time": 0, "events": 1},
    }
    assert user_stats([]) == {}


def test_active_users_inclusive_bounds_and_distinct():
    ss = sessionize([("a", 0), ("a", 10), ("a", 100), ("b", 10), ("b", 20)], 20)
    assert active_users(ss, 0) == 1
    assert active_users(ss, 10) == 2
    assert active_users(ss, 20) == 1
    assert active_users(ss, 21) == 0
    assert active_users(ss, 100) == 1
    # one user with two overlapping-time sessions is counted once
    s2 = [{"user": "a", "start": 0, "end": 10, "count": 1}, {"user": "a", "start": 5, "end": 15, "count": 1}]
    assert active_users(s2, 7) == 1


def test_peak_concurrency_touching_counts_as_concurrent():
    s = [
        {"user": "a", "start": 0, "end": 10, "count": 1},
        {"user": "b", "start": 10, "end": 20, "count": 1},
        {"user": "c", "start": 30, "end": 30, "count": 1},
    ]
    assert peak_concurrency(s) == 2
    assert peak_concurrency([]) == 0
    s3 = s + [{"user": "d", "start": 5, "end": 12, "count": 1}]
    assert peak_concurrency(s3) == 3
