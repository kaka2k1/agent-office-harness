import pytest

import leitner as m


def test_box_progression_and_due_days():
    d = m.Deck()
    d.add("a")
    assert d.review("a", True, 0) == 2
    assert d.due_cards(1) == [] and d.due_cards(2) == ["a"]
    assert d.review("a", True, 2) == 3
    assert d.review("a", True, 6) == 4 and d.review("a", True, 14) == 5 and d.review("a", True, 30) == 5
    assert d.mastered() == ["a"]
    assert d.review("a", False, 50) == 1
    assert d.due_cards(50) == [] and d.due_cards(51) == ["a"] and d.mastered() == []


def test_due_order_and_counts():
    d = m.Deck()
    for cid in "xyzw":
        d.add(cid)
    d.review("x", True, 0)
    d.review("y", True, 0)
    d.review("y", True, 2)
    assert d.due_cards(6) == ["w", "z", "x", "y"]
    assert d.box_counts() == {1: 2, 2: 1, 3: 1, 4: 0, 5: 0}
    assert len(d) == 4


def test_errors():
    d = m.Deck()
    d.add("a", day=3)
    assert d.due_cards(2) == [] and d.due_cards(3) == ["a"]
    with pytest.raises(ValueError):
        d.add("a")
    with pytest.raises(ValueError):
        d.review("zz", True, 0)
