import pytest

from matrixops import diagonals, rotate, rotate_in_place, spiral_matrix, spiral_order

M34 = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]


def test_spiral_order_rectangles():
    assert spiral_order(M34) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
    assert spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert spiral_order([[1, 2], [3, 4], [5, 6], [7, 8]]) == [1, 2, 4, 6, 8, 7, 5, 3]


def test_spiral_order_single_row_and_column_no_duplicates():
    assert spiral_order([[1, 2, 3]]) == [1, 2, 3]
    assert spiral_order([[1], [2], [3]]) == [1, 2, 3]
    assert spiral_order([[5]]) == [5]
    # a middle layer that degenerates into a single row / column must not be walked twice
    assert spiral_order([[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15]]) == \
        [1, 2, 3, 4, 5, 10, 15, 14, 13, 12, 11, 6, 7, 8, 9]
    assert spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]]) == \
        [1, 2, 3, 6, 9, 12, 15, 14, 13, 10, 7, 4, 5, 8, 11]


def test_spiral_order_counter_clockwise_goes_down_first():
    assert spiral_order(M34, clockwise=False) == [1, 5, 9, 10, 11, 12, 8, 4, 3, 2, 6, 7]
    assert spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]], clockwise=False) == [1, 4, 7, 8, 9, 6, 3, 2, 5]
    assert spiral_order([[1, 2, 3]], clockwise=False) == [1, 2, 3]
    assert spiral_order([[1], [2], [3]], clockwise=False) == [1, 2, 3]
    assert spiral_order([[1, 2], [3, 4], [5, 6], [7, 8]], clockwise=False) == [1, 3, 5, 7, 8, 6, 4, 2]


def test_spiral_empty_and_ragged():
    assert spiral_order([]) == []
    assert spiral_order([[]]) == []
    assert spiral_order([[], []]) == []
    with pytest.raises(ValueError):
        spiral_order([[1, 2], [3]])
    with pytest.raises(ValueError):
        spiral_order([1, 2, 3])


def test_spiral_matrix_fill():
    assert spiral_matrix(3, 3) == [[1, 2, 3], [8, 9, 4], [7, 6, 5]]
    assert spiral_matrix(3, 4) == [[1, 2, 3, 4], [10, 11, 12, 5], [9, 8, 7, 6]]
    assert spiral_matrix(4, 2) == [[1, 2], [8, 3], [7, 4], [6, 5]]
    assert spiral_matrix(1, 4) == [[1, 2, 3, 4]]
    assert spiral_matrix(3, 1) == [[1], [2], [3]]
    assert spiral_matrix(3, 3, clockwise=False) == [[1, 8, 7], [2, 9, 6], [3, 4, 5]]
    assert spiral_matrix(2, 3, clockwise=False) == [[1, 6, 5], [2, 3, 4]]


def test_spiral_matrix_roundtrip_and_zero():
    for r, c in [(1, 1), (2, 5), (5, 2), (6, 6), (7, 3)]:
        for cw in (True, False):
            g = spiral_matrix(r, c, clockwise=cw)
            assert spiral_order(g, clockwise=cw) == list(range(1, r * c + 1))
    assert spiral_matrix(0, 5) == [] and spiral_matrix(4, 0) == []
    for bad in [(-1, 2), (2, -1), (1.5, 2), (True, 2)]:
        with pytest.raises(ValueError):
            spiral_matrix(*bad)


def test_rotate_rectangular_swaps_dimensions():
    assert rotate(M34) == [[9, 5, 1], [10, 6, 2], [11, 7, 3], [12, 8, 4]]
    assert rotate(M34, 2) == [[12, 11, 10, 9], [8, 7, 6, 5], [4, 3, 2, 1]]
    assert rotate(M34, 3) == [[4, 8, 12], [3, 7, 11], [2, 6, 10], [1, 5, 9]]
    assert rotate(M34, 0) == M34 and rotate(M34, 4) == M34


def test_rotate_negative_and_large_k_and_no_aliasing():
    assert rotate(M34, -1) == rotate(M34, 3)
    assert rotate(M34, -6) == rotate(M34, 2)
    assert rotate(M34, 101) == rotate(M34, 1)
    out = rotate(M34, 0)
    assert out == M34 and out is not M34
    out[0][0] = 99
    assert M34[0][0] == 1
    assert M34 == [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]
    assert rotate([[1, 2, 3]]) == [[1], [2], [3]]
    assert rotate([]) == [] and rotate([[]], 3) == []
    with pytest.raises(ValueError):
        rotate([[1, 2], [3]])
    with pytest.raises(ValueError):
        rotate(M34, 1.0)


def test_rotate_in_place_square():
    m = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    row_ids = [id(r) for r in m]
    outer = m
    assert rotate_in_place(m) is None
    assert m == [[7, 4, 1], [8, 5, 2], [9, 6, 3]]
    assert m is outer and [id(r) for r in m] == row_ids
    rotate_in_place(m, -1)
    assert m == [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    rotate_in_place(m, 2)
    assert m == [[9, 8, 7], [6, 5, 4], [3, 2, 1]]
    rotate_in_place(m, 4)
    assert m == [[9, 8, 7], [6, 5, 4], [3, 2, 1]]


def test_rotate_in_place_even_size_and_errors():
    m = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16]]
    rotate_in_place(m, 1)
    assert m == [[13, 9, 5, 1], [14, 10, 6, 2], [15, 11, 7, 3], [16, 12, 8, 4]]
    one = [[7]]
    rotate_in_place(one, 3)
    assert one == [[7]]
    empty = []
    assert rotate_in_place(empty) is None and empty == []
    nonsq = [[1, 2, 3], [4, 5, 6]]
    with pytest.raises(ValueError):
        rotate_in_place(nonsq)
    assert nonsq == [[1, 2, 3], [4, 5, 6]]


def test_diagonals():
    assert diagonals([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [[1], [2, 4], [3, 5, 7], [6, 8], [9]]
    assert diagonals(M34) == [[1], [2, 5], [3, 6, 9], [4, 7, 10], [8, 11], [12]]
    assert diagonals([[1, 2, 3]]) == [[1], [2], [3]]
    assert diagonals([[1], [2], [3]]) == [[1], [2], [3]]
    assert diagonals([[1, 2], [3, 4], [5, 6]]) == [[1], [2, 3], [4, 5], [6]]
    assert diagonals([]) == [] and diagonals([[]]) == []
    with pytest.raises(ValueError):
        diagonals([[1], [2, 3]])
