import pytest

from funnel import biggest_dropoff, funnel, user_depths

STEPS = ["view", "cart", "pay"]


def test_simple_depths():
    ev = [
        ("a", 1, "view"), ("a", 2, "cart"), ("a", 3, "pay"),
        ("b", 1, "view"), ("b", 5, "cart"),
        ("c", 1, "view"),
        ("d", 1, "cart"),
    ]
    assert user_depths(ev, STEPS) == {"a": 3, "b": 2, "c": 1, "d": 0}


def test_funnel_rows_and_rates():
    ev = [
        ("a", 1, "view"), ("a", 2, "cart"), ("a", 3, "pay"),
        ("b", 1, "view"), ("b", 5, "cart"),
        ("c", 1, "view"),
        ("d", 1, "view"),
    ]
    rows = funnel(ev, STEPS)
    assert rows == [
        {"step": "view", "users": 4, "rate_prev": 1.0, "rate_total": 1.0},
        {"step": "cart", "users": 2, "rate_prev": 0.5, "rate_total": 0.5},
        {"step": "pay", "users": 1, "rate_prev": 0.5, "rate_total": 0.25},
    ]


def test_order_matters_and_unrelated_events_ignored():
    ev = [("a", 1, "pay"), ("a", 2, "cart"), ("a", 3, "view"), ("a", 4, "scroll"),
          ("b", 1, "view"), ("b", 2, "scroll"), ("b", 3, "pay"), ("b", 4, "cart")]
    d = user_depths(ev, STEPS)
    assert d == {"a": 1, "b": 2}


def test_unsorted_input_sorted_by_time():
    ev = [("a", 9, "pay"), ("a", 1, "view"), ("a", 5, "cart")]
    assert user_depths(ev, STEPS) == {"a": 3}


def test_same_timestamp_uses_input_order():
    ev = [("a", 5, "view"), ("a", 5, "cart"), ("a", 5, "pay")]
    assert user_depths(ev, STEPS) == {"a": 3}
    ev2 = [("a", 5, "pay"), ("a", 5, "cart"), ("a", 5, "view")]
    assert user_depths(ev2, STEPS) == {"a": 1}


def test_window_is_measured_from_first_step_inclusive():
    ev = [("a", 0, "view"), ("a", 5, "cart"), ("a", 10, "pay")]
    assert user_depths(ev, STEPS, window=10) == {"a": 3}
    assert user_depths(ev, STEPS, window=9) == {"a": 2}
    assert user_depths(ev, STEPS, window=4) == {"a": 1}
    assert user_depths(ev, STEPS, window=None) == {"a": 3}


def test_later_attempt_can_succeed_after_expired_first_attempt():
    ev = [("a", 0, "view"), ("a", 100, "view"), ("a", 105, "cart"), ("a", 110, "pay")]
    assert user_depths(ev, STEPS, window=20) == {"a": 3}
    # first attempt alone would reach only depth 1
    assert user_depths(ev[:1] + ev[2:], STEPS, window=20) == {"a": 1}


def test_cart_before_second_view_does_not_count_for_that_attempt():
    ev = [("a", 0, "view"), ("a", 50, "cart"), ("a", 60, "view"), ("a", 65, "pay")]
    # attempt 1: view@0, cart@50 (window 100 ok), pay@65 ok -> 3
    assert user_depths(ev, STEPS, window=100) == {"a": 3}
    # attempt 2 (view@60) has no cart after it; attempt 1 window 55: cart ok(50), pay@65 > 55 -> depth 2
    assert user_depths(ev, STEPS, window=55) == {"a": 2}


def test_repeated_events_and_single_step():
    ev = [("a", 1, "view"), ("a", 2, "view"), ("b", 1, "cart")]
    assert user_depths(ev, ["view"]) == {"a": 1, "b": 0}
    rows = funnel(ev, ["view"])
    assert rows == [{"step": "view", "users": 1, "rate_prev": 1.0, "rate_total": 1.0}]


def test_empty_funnel_rates():
    rows = funnel([], STEPS)
    assert rows == [{"step": s, "users": 0, "rate_prev": 0.0, "rate_total": 0.0} for s in STEPS]
    rows = funnel([("x", 1, "cart")], STEPS)
    assert rows[0]["users"] == 0 and rows[0]["rate_prev"] == 0.0


def test_rounding_and_biggest_dropoff():
    ev = []
    for i in range(3):
        ev.append(("u%d" % i, 1, "view"))
    ev.append(("u0", 2, "cart"))
    rows = funnel(ev, STEPS)
    assert rows[1]["rate_prev"] == 0.3333 and rows[1]["rate_total"] == 0.3333
    assert rows[2] == {"step": "pay", "users": 0, "rate_prev": 0.0, "rate_total": 0.0}
    assert biggest_dropoff(rows) == "pay"
    assert biggest_dropoff(rows[:1]) is None
    tie = [{"step": "a", "rate_prev": 1.0}, {"step": "b", "rate_prev": 0.5}, {"step": "c", "rate_prev": 0.5}]
    assert biggest_dropoff(tie) == "b"


def test_validation():
    with pytest.raises(ValueError):
        funnel([], [])
    with pytest.raises(ValueError):
        funnel([], ["a", "b", "a"])
    with pytest.raises(ValueError):
        user_depths([], ["a"], window=-1)
