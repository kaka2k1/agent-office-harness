import pytest

from pickpath import group_by_aisle, order_picks, parse_location, walk_distance


def test_parse_location():
    assert parse_location("A-03-2") == ("A", 3, 2)
    assert parse_location("  BC-120-10 ") == ("BC", 120, 10)


@pytest.mark.parametrize("bad", ["a-03-2", "A-3", "A-03-2-1", "A03-2", "A-1234-1", "A-03-123", "", "-03-2", "A--2", "A-03-x"])
def test_parse_location_rejects(bad):
    with pytest.raises(ValueError):
        parse_location(bad)


def test_order_single_aisle_ascending():
    assert order_picks(["A-10-1", "A-02-1", "A-05-1"]) == ["A-02-1", "A-05-1", "A-10-1"]


def test_order_snake_alternates_direction():
    picks = ["A-02-1", "A-09-1", "B-02-1", "B-09-1", "C-02-1", "C-09-1"]
    assert order_picks(picks) == ["A-02-1", "A-09-1", "B-09-1", "B-02-1", "C-02-1", "C-09-1"]


def test_direction_depends_on_rank_among_present_aisles_not_letter():
    # aisles present: A, C, D -> ranks 0, 1, 2 -> C is walked DESCENDING although "C" is the 3rd letter (odd index)
    picks = ["D-01-1", "C-01-1", "A-01-1", "C-07-1", "D-07-1", "A-07-1"]
    assert order_picks(picks) == ["A-01-1", "A-07-1", "C-07-1", "C-01-1", "D-01-1", "D-07-1"]
    # only B and D present: B is first (ascending), D second (descending)
    assert order_picks(["D-01-1", "B-01-1", "B-05-1", "D-05-1"]) == ["B-01-1", "B-05-1", "D-05-1", "D-01-1"]


def test_levels_always_ascending_within_same_bay():
    picks = ["A-04-3", "A-04-1", "B-04-2", "B-04-1", "B-06-1"]
    assert order_picks(picks) == ["A-04-1", "A-04-3", "B-06-1", "B-04-1", "B-04-2"]


def test_aisle_order_is_length_then_alphabetical():
    picks = ["AA-01-1", "Z-01-1", "B-01-1"]
    assert order_picks(picks) == ["B-01-1", "Z-01-1", "AA-01-1"]
    # AA has rank 2 -> ascending
    picks = ["AA-01-1", "AA-09-1", "Z-01-1", "B-01-1"]
    assert order_picks(picks) == ["B-01-1", "Z-01-1", "AA-01-1", "AA-09-1"]


def test_order_keeps_duplicates_and_strips_whitespace():
    assert order_picks(["A-03-1", " A-03-1", "A-01-1 "]) == ["A-01-1", "A-03-1", "A-03-1"]


def test_order_empty_and_invalid():
    assert order_picks([]) == []
    with pytest.raises(ValueError):
        order_picks(["A-01-1", "oops"])


def test_walk_distance():
    assert walk_distance([]) == 0
    assert walk_distance(["A-05-1"]) == 0
    assert walk_distance(["A-02-1", "A-09-1"]) == 7
    # aisle change A->B costs 3 plus the bay distance
    assert walk_distance(["A-09-1", "B-09-2"]) == 3
    assert walk_distance(["A-02-1", "A-09-1", "B-09-1", "B-02-1", "C-02-1"]) == 7 + 3 + 7 + 3


def test_walk_distance_aisle_numbers_base26():
    # Z=26, AA=27 -> adjacent aisles, cost 3
    assert walk_distance(["Z-04-1", "AA-04-1"]) == 3
    assert walk_distance(["A-01-1", "C-01-1"]) == 6


def test_group_by_aisle():
    order = order_picks(["A-02-1", "A-09-1", "B-02-1", "B-09-1", "C-02-1"])
    assert group_by_aisle(order) == [
        ("A", ["A-02-1", "A-09-1"]),
        ("B", ["B-09-1", "B-02-1"]),
        ("C", ["C-02-1"]),
    ]
    assert group_by_aisle([]) == []
    # consecutive grouping only: a returning aisle opens a new group
    assert group_by_aisle(["A-01-1", "B-01-1", "A-02-1"]) == [("A", ["A-01-1"]), ("B", ["B-01-1"]), ("A", ["A-02-1"])]
