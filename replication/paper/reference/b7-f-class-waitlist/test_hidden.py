import pytest

import waitlist as m


def test_old_behaviour_with_defaults():
    s = m.Section(2)
    assert [s.enroll(x) for x in "abcd"] == ["enrolled", "enrolled", "waitlisted", "waitlisted"]
    assert s.drop("a") == ["c"]
    assert s.enrolled() == ["b", "c"] and s.waitlist() == ["d"] and s.position("d") == 1
    assert s.set_capacity(3) == ["d"]
    with pytest.raises(ValueError):
        s.enroll("b")
    with pytest.raises(ValueError):
        s.drop("nobody")


def test_group_sizes_skip_over_by_default():
    s = m.Section(5)
    assert s.enroll("A", 3) == "enrolled"
    assert s.enroll("B", 3) == "waitlisted"
    assert s.enroll("C", size=2) == "enrolled"           # B does not fit, C does
    assert s.enroll("D") == "waitlisted"
    assert (s.seats_used(), s.seats_free()) == (5, 0)
    assert s.waitlist() == ["B", "D"]
    assert s.drop("C") == ["D"]                            # free 2: B (3) is skipped, D (1) fits
    assert s.waitlist() == ["B"] and s.seats_free() == 1
    assert s.drop("A") == ["B"]
    assert s.enrolled() == ["D", "B"] and s.seats_used() == 4


def test_strict_fifo_blocks_everything_behind_a_misfit():
    s = m.Section(5, strict_fifo=True)
    assert s.enroll("A", 3) == "enrolled"
    assert s.enroll("B", 3) == "waitlisted"
    assert s.enroll("C", 2) == "waitlisted"              # fits (2 free) but B is ahead of it
    assert s.waitlist() == ["B", "C"] and s.seats_free() == 2
    assert s.drop("A") == ["B", "C"]
    assert s.enrolled() == ["B", "C"] and s.waitlist() == []


def test_newcomer_that_fits_depends_on_strictness():
    for strict, expected in ((True, "waitlisted"), (False, "enrolled")):
        s = m.Section(3, strict)
        assert s.enroll("a", 2) == "enrolled"
        assert s.enroll("b", 2) == "waitlisted"
        assert s.enroll("c", 1) == expected


def test_size_validation():
    s = m.Section(3)
    for bad in (0, -1, 4, 1.5):
        with pytest.raises(ValueError):
            s.enroll("x", bad)
    assert s.enroll("x") == "enrolled"
    assert m.Section(3).enroll("g", 3) == "enrolled"
    with pytest.raises(ValueError):
        s.enroll("x")


def test_priority_orders_the_waitlist_fifo_within_priority():
    s = m.Section(1)
    s.enroll("a")
    for name, prio in (("b", 0), ("c", 2), ("d", 2), ("e", 1)):
        assert s.enroll(name, priority=prio) == "waitlisted"
    assert s.waitlist() == ["c", "d", "e", "b"]
    assert s.position("e") == 3 and s.position("b") == 4 and s.position("a") is None
    assert s.drop("a") == ["c"]
    assert s.waitlist() == ["d", "e", "b"]
    assert s.enroll("z", priority=9) == "waitlisted"     # nobody is evicted
    assert s.waitlist() == ["z", "d", "e", "b"] and s.enrolled() == ["c"]


def test_dropping_a_waiting_entry_can_promote_in_strict_mode():
    s = m.Section(4, strict_fifo=True)
    s.enroll("a", 3)
    s.enroll("b", 2)
    assert s.enroll("c", 1) == "waitlisted"
    assert s.drop("b") == ["c"]
    assert s.enrolled() == ["a", "c"]
    s = m.Section(4, True)
    s.enroll("a", 3)
    for name, size in (("b", 2), ("c", 2), ("d", 1)):
        s.enroll(name, size)
    assert s.drop("b") == []                              # head c(2) still does not fit
    assert s.drop("c") == ["d"]


def test_non_strict_small_entry_does_not_wait_behind_misfit():
    s = m.Section(4)
    s.enroll("a", 3)
    s.enroll("b", 2)
    assert s.enroll("c", 1) == "enrolled"
    assert s.drop("b") == [] and s.enrolled() == ["a", "c"]


def test_set_capacity_growth_skip_vs_strict():
    for strict, promoted, left in ((False, ["b", "d"], ["c"]), (True, ["b"], ["c", "d"])):
        s = m.Section(2, strict)
        s.enroll("a", 2)
        for name, size in (("b", 1), ("c", 2), ("d", 1)):
            assert s.enroll(name, size) == "waitlisted"
        assert s.set_capacity(4) == promoted
        assert s.waitlist() == left and s.position("c") == 1


def test_shrinking_capacity_evicts_nobody():
    s = m.Section(3)
    s.enroll("a", 2)
    s.enroll("b", 1)
    assert s.set_capacity(1) == []
    assert s.enrolled() == ["a", "b"] and s.seats_used() == 3 and s.seats_free() == 0
    assert s.enroll("c") == "waitlisted"
    with pytest.raises(ValueError):
        s.enroll("big", 2)
    assert s.drop("a") == []                              # still 1 seat used of 1
    assert s.drop("b") == ["c"]


def test_multiple_promotions_in_waitlist_order():
    s = m.Section(4)
    s.enroll("a", 4)
    for name, size in (("b", 2), ("c", 3), ("d", 1), ("e", 2)):
        s.enroll(name, size)
    assert s.drop("a") == ["b", "d"]
    assert s.waitlist() == ["c", "e"] and s.enrolled() == ["b", "d"] and s.seats_free() == 1


def test_strict_with_priority_head_decides():
    s = m.Section(2, strict_fifo=True)
    s.enroll("a", 2)
    s.enroll("b", 2)
    s.enroll("c", 1, priority=5)
    assert s.waitlist() == ["c", "b"]
    assert s.drop("a") == ["c"]
    assert s.waitlist() == ["b"] and s.seats_free() == 1
