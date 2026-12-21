import pytest

import yacht as m


def test_no_wild_matches_old_rules():
    assert m.score("full_house", [2, 2, 3, 3, 3]) == 25
    assert m.score("full_house", [4, 4, 4, 4, 4]) == 0
    assert m.score("large_straight", [2, 3, 4, 5, 6]) == 40
    assert m.score("small_straight", [1, 2, 3, 4, 4], wild=None) == 30
    assert m.score("chance", [1, 2, 3, 4, 5]) == 15
    assert list(m.score_all([1, 2, 3, 4, 5])) == m.CATEGORIES


def test_wild_upper_categories_count_jokers():
    assert m.score("fives", [5, 5, 2, 1, 1], wild=1) == 20
    assert m.score("fives", [5, 5, 2, 1, 1]) == 10
    assert m.score("fives", [5, 5, 2, 1, 1], wild=2) == 15
    assert m.score("twos", [5, 5, 2, 1, 1], wild=5) == 6      # the two 5s are jokers: 2 + 2 + 2
    assert m.score("ones", [5, 5, 2, 1, 1], 5) == 4
    assert m.score("sixes", [1, 1, 1, 1, 1], wild=1) == 30


def test_wild_chance_and_sum_kinds_take_best_assignment():
    assert m.score("chance", [1, 2, 3, 4, 5], wild=1) == 20
    assert m.score("chance", [6, 6, 6, 6, 6], wild=6) == 30
    assert m.score("three_kind", [1, 1, 2, 3, 4], wild=1) == 17     # 4,4 + 2,3,4
    assert m.score("three_kind", [1, 2, 3, 4, 5], wild=1) == 0      # a single joker cannot make three of a kind
    assert m.score("four_kind", [3, 3, 3, 6, 1], wild=1) == 18
    assert m.score("four_kind", [3, 3, 5, 6, 1], wild=1) == 0


def test_wild_full_house_rules():
    assert m.score("full_house", [2, 2, 3, 3, 5], wild=5) == 25
    assert m.score("full_house", [4, 4, 4, 4, 1], wild=1) == 0       # 4,4,4,4,x is never 3+2
    assert m.score("full_house", [4, 4, 4, 1, 1], wild=1) == 25      # jokers become one pair (e.g. 5,5 or 6,6)
    assert m.score("full_house", [6, 6, 6, 6, 6], wild=6) == 25      # all five dice are jokers
    assert m.score("full_house", [2, 3, 4, 5, 6], wild=6) == 0


def test_wild_yahtzee_and_straights():
    assert m.score("yahtzee", [6, 6, 6, 6, 2], wild=2) == 50
    assert m.score("yahtzee", [6, 6, 6, 3, 2], wild=2) == 0
    assert m.score("large_straight", [1, 1, 3, 4, 5], wild=1) == 40
    assert m.score("large_straight", [1, 3, 4, 6, 6], wild=1) == 0
    assert m.score("small_straight", [1, 3, 4, 6, 6], wild=1) == 30
    assert m.score("small_straight", [1, 1, 1, 6, 6], wild=6) == 0   # only 1 + two jokers = 3 distinct values


def test_wild_validation():
    for bad in (0, 7, -1):
        with pytest.raises(ValueError):
            m.score("chance", [1, 2, 3, 4, 5], wild=bad)
        with pytest.raises(ValueError):
            m.score_all([1, 2, 3, 4, 5], bad)
    with pytest.raises(ValueError):
        m.score("chance", [1, 2, 3, 4], wild=1)
    with pytest.raises(ValueError):
        m.best_category([1, 2, 3, 4, 7], wild=2)
    with pytest.raises(ValueError):
        m.score("bogus", [1, 2, 3, 4, 5], wild=3)


def test_score_all_with_wild():
    all_ = m.score_all([6, 6, 6, 6, 6], wild=6)
    assert list(all_) == m.CATEGORIES
    assert all_["ones"] == 5 and all_["sixes"] == 30 and all_["yahtzee"] == 50 and all_["large_straight"] == 40
    assert all_["full_house"] == 25 and all_["small_straight"] == 30 and all_["chance"] == 30


def test_best_category_with_wild_and_ties():
    assert m.best_category([6, 6, 6, 6, 6], wild=6) == ("yahtzee", 50)
    assert m.best_category([6, 6, 6, 6, 6], ("yahtzee",), 6) == ("large_straight", 40)
    assert m.best_category([6, 6, 6, 6, 6], used=("yahtzee", "large_straight"), wild=6) == ("sixes", 30)
    assert m.best_category([2, 2, 3, 3, 3], used=("full_house",)) == ("three_kind", 13)
    assert m.best_category([2, 2, 3, 3, 3], wild=1) == ("full_house", 25)
    assert m.best_category([1, 1, 1, 1, 1], used=m.CATEGORIES, wild=1) is None


def test_sheet_with_wild_and_bonus_boundary():
    rolls = [("ones", [1, 1, 1, 2, 3]), ("twos", [2, 2, 2, 5, 6]), ("threes", [3, 3, 3, 1, 2]),
             ("fours", [4, 4, 4, 1, 2]), ("fives", [5, 5, 5, 1, 2]), ("sixes", [6, 6, 6, 1, 2])]
    r = m.score_sheet(rolls)
    assert r == {"upper": 63, "bonus": 35, "lower": 0, "total": 98}
    rolls[0] = ("ones", [1, 1, 2, 3, 4])
    assert m.score_sheet(rolls) == {"upper": 62, "bonus": 0, "lower": 0, "total": 62}
    assert m.score_sheet([]) == {"upper": 0, "bonus": 0, "lower": 0, "total": 0}


def test_sheet_wild_lifts_bonus():
    rolls = [("ones", [1, 1, 2, 3, 4]), ("twos", [2, 2, 2, 5, 6]), ("threes", [3, 3, 3, 5, 6]),
             ("fours", [4, 4, 4, 5, 6]), ("fives", [5, 5, 5, 2, 3]), ("sixes", [6, 6, 6, 1, 2]),
             ("yahtzee", [3, 3, 3, 3, 3]), ("chance", [1, 2, 3, 4, 5])]
    assert m.score_sheet(rolls) == {"upper": 62, "bonus": 0, "lower": 65, "total": 127}
    r = m.score_sheet(rolls, wild=1)
    # the 1s are jokers: ones 2, sixes 6+6+6+6 = 24, chance 6+2+3+4+5 = 20 (bonus computed on the joker scores)
    assert r == {"upper": 68, "bonus": 35, "lower": 70, "total": 173}


def test_sheet_errors():
    with pytest.raises(ValueError):
        m.score_sheet([("chance", [1, 1, 1, 1, 1]), ("chance", [2, 2, 2, 2, 2])], wild=3)
    with pytest.raises(ValueError):
        m.score_sheet([("nope", [1, 1, 1, 1, 1])])
