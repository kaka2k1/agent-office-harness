import pytest

from seatmap import SeatMap


def test_first_allocation_is_most_central_block_in_front_row():
    m = SeatMap(3, [2, 4, 2])
    assert m.allocate(2, "A") == [(1, 4), (1, 5)]
    assert m.free_count() == 22


def test_single_seat_prefers_center_then_left():
    m = SeatMap(1, [3, 3])
    # total 6, center 3.5: seats 3 and 4 are equally central -> the left one
    assert m.allocate(1, "a") == [(1, 3)]
    assert m.allocate(1, "b") == [(1, 4)]
    assert m.allocate(1, "c") == [(1, 2)]
    assert m.allocate(1, "d") == [(1, 5)]


def test_front_row_beats_better_centering_in_later_row():
    m = SeatMap(3, [2, 4, 2])
    m.allocate(2, "A")  # row 1 seats 4,5
    got = m.allocate(3, "B")
    # row 1 has no 3 contiguous free seats inside one section -> row 2, tie of centering -> leftmost
    assert got == [(2, 3), (2, 4), (2, 5)]


def test_aisle_breaks_adjacency():
    m = SeatMap(1, [2, 2])
    # 4 free seats in the row, but split by an aisle
    assert m.allocate(3, "x") is None
    assert m.allocate(4, "y") is None
    assert m.free_count() == 4
    assert m.allocate(2, "z") == [(1, 1), (1, 2)]


def test_pair_in_single_section_when_row_has_two_sections_of_two():
    m = SeatMap(1, [2, 2])
    # both blocks [1,2] and [3,4] are equally far from the center (2.5): centers 1.5 and 3.5 -> tie, left wins
    assert m.allocate(2, "p") == [(1, 1), (1, 2)]
    assert m.allocate(2, "q") == [(1, 3), (1, 4)]
    assert m.allocate(1, "r") is None


def test_failed_allocation_changes_nothing():
    m = SeatMap(1, [3])
    assert m.allocate(2, "a") == [(1, 1), (1, 2)]
    before = m.render()
    free = m.free_count()
    assert m.allocate(5, "big") is None
    assert m.render() == before
    assert m.free_count() == free
    # the id of a failed allocation is not consumed
    assert m.allocate(1, "big") is not None


def test_blocked_seats_are_skipped():
    m2 = SeatMap(2, [3, 3])
    m2.block(1, 3)
    m2.block(1, 4)
    # row 1: free 1,2 | 5,6 -> centers 1.5 and 5.5, center of row 3.5 -> equal distance 2 -> left
    assert m2.allocate(2, "a") == [(1, 1), (1, 2)]
    assert m2.allocate(2, "b") == [(1, 5), (1, 6)]
    # row 1 is now full, row 2: blocks [2,3] and [4,5] are both 1 away from the center -> left
    assert m2.allocate(2, "c") == [(2, 2), (2, 3)]
    assert m2.allocate(3, "d") == [(2, 4), (2, 5), (2, 6)]


def test_release_frees_seats_and_allows_reuse_of_id():
    m = SeatMap(1, [4])
    assert m.allocate(2, "a") == [(1, 2), (1, 3)]
    assert m.free_count() == 2
    assert m.release("a") == 2
    assert m.free_count() == 4
    assert m.allocate(2, "a") == [(1, 2), (1, 3)]


def test_release_unknown_raises_keyerror():
    m = SeatMap(1, [4])
    with pytest.raises(KeyError):
        m.release("nope")
    with pytest.raises(KeyError):
        m.seats_of("nope")


def test_duplicate_booking_id_and_bad_n():
    m = SeatMap(2, [4])
    m.allocate(1, "a")
    with pytest.raises(ValueError):
        m.allocate(1, "a")
    with pytest.raises(ValueError):
        m.allocate(0, "z")
    with pytest.raises(ValueError):
        m.allocate(-2, "z")


def test_block_validation():
    m = SeatMap(2, [2, 2])
    m.allocate(1, "a")
    seats = m.seats_of("a")
    with pytest.raises(ValueError):
        m.block(*seats[0])
    with pytest.raises(ValueError):
        m.block(0, 1)
    with pytest.raises(ValueError):
        m.block(1, 5)
    with pytest.raises(ValueError):
        m.block(3, 1)
    assert m.is_free(2, 1)
    m.block(2, 1)
    assert not m.is_free(2, 1)


def test_render_marks_and_sections():
    m = SeatMap(2, [2, 3])
    m.block(1, 1)
    assert m.allocate(2, "a") == [(1, 3), (1, 4)]
    assert m.render() == ["#. oo.", ".. ..."]


def test_layout_validation():
    with pytest.raises(ValueError):
        SeatMap(0, [3])
    with pytest.raises(ValueError):
        SeatMap(2, [])
    with pytest.raises(ValueError):
        SeatMap(2, [3, 0])
