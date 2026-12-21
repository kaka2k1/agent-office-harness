import pytest

import yacht as m


def test_upper_and_kinds():
    assert m.score("fives", [5, 5, 2, 1, 5]) == 15
    assert m.score("sixes", [1, 2, 3, 4, 5]) == 0
    assert m.score("three_kind", [3, 3, 3, 1, 6]) == 16
    assert m.score("three_kind", [3, 3, 1, 1, 6]) == 0
    assert m.score("four_kind", [2, 2, 2, 2, 6]) == 14
    assert m.score("four_kind", [2, 2, 2, 5, 6]) == 0


def test_full_house_straights_yahtzee_chance():
    assert m.score("full_house", [2, 2, 3, 3, 3]) == 25
    assert m.score("full_house", [4, 4, 4, 4, 4]) == 0
    assert m.score("small_straight", [1, 2, 3, 4, 4]) == 30
    assert m.score("small_straight", [1, 2, 3, 5, 6]) == 0
    assert m.score("large_straight", [6, 5, 4, 3, 2]) == 40
    assert m.score("large_straight", [1, 2, 3, 4, 6]) == 0
    assert m.score("yahtzee", [4, 4, 4, 4, 4]) == 50
    assert m.score("chance", [1, 2, 3, 4, 6]) == 16


def test_validation():
    for dice in ([1, 2, 3, 4], [1, 2, 3, 4, 7], [0, 1, 2, 3, 4]):
        with pytest.raises(ValueError):
            m.score("chance", dice)
    with pytest.raises(ValueError):
        m.score("bogus", [1, 2, 3, 4, 5])


def test_best_and_sheet():
    assert m.best_category([2, 2, 3, 3, 3]) == ("full_house", 25)
    assert m.best_category([2, 2, 3, 3, 3], used=("full_house",)) == ("three_kind", 13)
    assert m.best_category([1, 1, 1, 1, 1], used=m.CATEGORIES) is None
    r = m.score_sheet([("sixes", [6, 6, 6, 1, 1]), ("yahtzee", [2] * 5)])
    assert r == {"upper": 18, "bonus": 0, "lower": 50, "total": 68}
    with pytest.raises(ValueError):
        m.score_sheet([("chance", [1, 1, 1, 1, 1]), ("chance", [2, 2, 2, 2, 2])])
