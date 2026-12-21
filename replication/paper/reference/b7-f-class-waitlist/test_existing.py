import pytest

import waitlist as m


def test_enroll_and_waitlist():
    s = m.Section(2)
    assert [s.enroll(x) for x in "abcd"] == ["enrolled", "enrolled", "waitlisted", "waitlisted"]
    assert s.enrolled() == ["a", "b"] and s.waitlist() == ["c", "d"]
    assert s.seats_used() == 2 and s.seats_free() == 0
    assert s.position("d") == 2 and s.position("a") is None and s.position("zz") is None
    with pytest.raises(ValueError):
        s.enroll("a")
    with pytest.raises(ValueError):
        s.enroll("c")


def test_drop_promotes_in_order():
    s = m.Section(2)
    for x in "abcd":
        s.enroll(x)
    assert s.drop("a") == ["c"]
    assert s.enrolled() == ["b", "c"] and s.waitlist() == ["d"]
    assert s.drop("d") == []
    assert s.drop("b") == [] and s.seats_free() == 1
    with pytest.raises(ValueError):
        s.drop("nobody")


def test_set_capacity():
    s = m.Section(1)
    for x in "abc":
        s.enroll(x)
    assert s.set_capacity(3) == ["b", "c"]
    assert s.set_capacity(1) == [] and s.enrolled() == ["a", "b", "c"] and s.seats_free() == 0
    with pytest.raises(ValueError):
        s.set_capacity(-1)
    with pytest.raises(ValueError):
        m.Section(-2)
