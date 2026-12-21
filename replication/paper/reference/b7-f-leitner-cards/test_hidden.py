import pytest

import leitner as m


def deck(**kw):
    d = m.Deck(**kw)
    for cid in "abcd":
        d.add(cid)
    return d


def test_defaults_match_old_behaviour():
    d = m.Deck()
    d.add("a")
    assert [d.review("a", True, day) for day in (0, 2, 6, 14, 30)] == [2, 3, 4, 5, 5]
    assert d.mastered() == ["a"] and d.box_counts() == {1: 0, 2: 0, 3: 0, 4: 0, 5: 1}
    assert d.review("a", False, 40) == 1 and d.due_cards(41) == ["a"]
    assert d.leeches() == []


def test_custom_intervals_set_box_count_and_due_days():
    d = m.Deck(intervals=(1, 3, 7))
    d.add("a")
    assert d.box_counts() == {1: 1, 2: 0, 3: 0}
    assert d.review("a", True, 0) == 2
    assert d.due_cards(2) == [] and d.due_cards(3) == ["a"]
    assert d.review("a", True, 3) == 3
    assert d.due_cards(9) == [] and d.due_cards(10) == ["a"]
    assert d.review("a", True, 10) == 3                      # top box stays
    assert d.due_cards(16) == [] and d.due_cards(17) == ["a"]
    assert d.mastered() == ["a"]
    one = m.Deck((5,))
    one.add("z")
    assert one.review("z", True, 1) == 1 and one.review("z", False, 2) == 1
    assert one.mastered() == ["z"] and one.due_cards(6) == [] and one.due_cards(7) == ["z"]


def test_constructor_validation():
    for bad in ((), (1, 0), (2, -1), (1, 2.5), (1, "2")):
        with pytest.raises(ValueError):
            m.Deck(intervals=bad)
    with pytest.raises(ValueError):
        m.Deck(lapse="forget")
    for bad in (0, -2, 1.5):
        with pytest.raises(ValueError):
            m.Deck(leech_threshold=bad)
    assert m.Deck(leech_threshold=1) is not None


def test_lapse_reset_vs_drop():
    for lapse, expected in (("reset", 1), ("drop", 4)):
        d = m.Deck(lapse=lapse)
        d.add("a")
        for day in (0, 2, 6, 14):
            d.review("a", True, day)                         # now in box 5
        assert d.review("a", False, 30) == expected
        assert d.due_cards(30 + m.INTERVALS[expected - 1] - 1) == []
        assert d.due_cards(30 + m.INTERVALS[expected - 1]) == ["a"]
    d = m.Deck(lapse="drop")
    d.add("a")
    assert d.review("a", False, 0) == 1 and d.review("a", False, 1) == 1
    assert d.review("a", True, 2) == 2 and d.review("a", False, 4) == 1


def test_due_limit_keeps_the_old_order():
    d = deck()
    d.review("a", True, 0)
    d.review("b", True, 0)
    d.review("b", True, 2)
    assert d.due_cards(6) == ["c", "d", "a", "b"]
    assert d.due_cards(6, limit=2) == ["c", "d"]
    assert d.due_cards(6, 3) == ["c", "d", "a"]
    assert d.due_cards(6, 0) == [] and d.due_cards(6, 10) == ["c", "d", "a", "b"]
    assert d.due_cards(0, limit=1) == ["c"]
    with pytest.raises(ValueError):
        d.due_cards(6, -1)


def test_leech_suspension_counts_total_wrong_answers():
    d = m.Deck(leech_threshold=3)
    d.add("c")
    assert d.review("c", False, 0) == 1
    assert d.review("c", True, 1) == 2
    assert d.review("c", False, 3) == 1
    assert d.review("c", True, 4) == 2 and d.leeches() == []     # correct answers never reset the count
    assert d.review("c", False, 6) == 1                          # third wrong answer
    assert d.leeches() == ["c"]
    assert d.due_cards(100) == [] and d.mastered() == [] and len(d) == 1
    assert d.box_counts() == {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    with pytest.raises(ValueError):
        d.review("c", True, 7)


def test_threshold_one_suspends_on_first_wrong_and_none_never():
    d = m.Deck(leech_threshold=1)
    d.add("a")
    d.add("b")
    d.review("a", True, 0)
    assert d.leeches() == []
    d.review("a", False, 2)
    assert d.leeches() == ["a"] and d.due_cards(50) == ["b"]
    n = m.Deck()
    n.add("x")
    for day in range(20):
        n.review("x", False, day)
    assert n.leeches() == [] and n.due_cards(40) == ["x"]


def test_suspended_cards_are_excluded_from_views():
    d = m.Deck(intervals=(1, 2, 3), leech_threshold=2)
    for cid in ("a", "b", "c"):
        d.add(cid)
    for cid in ("a", "b", "c"):
        d.review(cid, True, 0)
        d.review(cid, True, 2)                                  # all in the top box 3
    assert d.mastered() == ["a", "b", "c"] and d.box_counts() == {1: 0, 2: 0, 3: 3}
    d.review("b", False, 5)
    d.review("b", True, 6)
    d.review("b", False, 8)                                     # second lapse -> suspended in box 1
    assert d.leeches() == ["b"]
    assert d.mastered() == ["a", "c"]
    assert d.box_counts() == {1: 0, 2: 0, 3: 2}
    assert d.due_cards(1000) == ["a", "c"]


def test_unsuspend_resets_the_card():
    d = m.Deck(leech_threshold=2)
    d.add("a")
    d.review("a", False, 0)
    d.review("a", False, 1)
    assert d.leeches() == ["a"]
    d.unsuspend("a", 20)
    assert d.leeches() == [] and d.due_cards(19) == [] and d.due_cards(20) == ["a"]
    assert d.box_counts()[1] == 1
    assert d.review("a", False, 20) == 1 and d.leeches() == []          # lapses restarted from 0
    assert d.review("a", False, 21) == 1 and d.leeches() == ["a"]
    with pytest.raises(ValueError):
        d.unsuspend("nope", 5)
    d.unsuspend("a", 30)
    with pytest.raises(ValueError):
        d.unsuspend("a", 31)                                     # no longer suspended
