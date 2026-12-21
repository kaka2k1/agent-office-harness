import pytest

from sparse import SparseMatrix


def test_construct_drops_zeros_and_validates():
    m = SparseMatrix(2, 3, {(0, 1): 5, (1, 2): 0, (1, 0): -2})
    assert m.nnz() == 2
    assert m.shape == (2, 3)
    assert m.items() == [((0, 1), 5), ((1, 0), -2)]
    with pytest.raises(ValueError):
        SparseMatrix(0, 3)
    with pytest.raises(ValueError):
        SparseMatrix(2, -1)
    with pytest.raises(ValueError):
        SparseMatrix(2, 2, {(2, 0): 1})
    with pytest.raises(ValueError):
        SparseMatrix(2, 2, {(0, -1): 1})


def test_dense_roundtrip():
    d = [[1, 0, 0], [0, 0, 2], [0, 3, 0]]
    m = SparseMatrix.from_dense(d)
    assert m.shape == (3, 3) and m.nnz() == 3
    assert m.to_dense() == d
    assert SparseMatrix.from_dense([[0, 0]]).nnz() == 0
    with pytest.raises(ValueError):
        SparseMatrix.from_dense([])
    with pytest.raises(ValueError):
        SparseMatrix.from_dense([[1, 2], [3]])
    with pytest.raises(ValueError):
        SparseMatrix.from_dense([[]])


def test_get_set():
    m = SparseMatrix(2, 2)
    assert m.get(0, 0) == 0
    m.set(0, 1, 7)
    assert m.get(0, 1) == 7 and m.nnz() == 1
    m.set(0, 1, 0)
    assert m.nnz() == 0 and m.items() == []
    m.set(1, 1, 4)
    m.set(1, 1, 9)
    assert m.get(1, 1) == 9 and m.nnz() == 1
    with pytest.raises(ValueError):
        m.get(2, 0)
    with pytest.raises(ValueError):
        m.set(0, 2, 1)


def test_items_row_major_order():
    m = SparseMatrix(3, 3, {(2, 0): 1, (0, 2): 2, (0, 1): 3, (1, 1): 4})
    assert [k for k, _ in m.items()] == [(0, 1), (0, 2), (1, 1), (2, 0)]


def test_add_cancelling_entries_not_stored():
    a = SparseMatrix.from_dense([[1, 2], [0, 3]])
    b = SparseMatrix.from_dense([[-1, 0], [4, -3]])
    s = a.add(b)
    assert s.to_dense() == [[0, 2], [4, 0]]
    assert s.nnz() == 2
    assert s.items() == [((0, 1), 2), ((1, 0), 4)]
    assert a.add(a.scale(-1)) == SparseMatrix(2, 2)
    assert a.add(a.scale(-1)).nnz() == 0


def test_add_shape_mismatch_and_no_mutation():
    a = SparseMatrix.from_dense([[1, 2]])
    b = SparseMatrix.from_dense([[1], [2]])
    with pytest.raises(ValueError):
        a.add(b)
    c = SparseMatrix.from_dense([[5, 6]])
    a.add(c)
    assert a.to_dense() == [[1, 2]] and c.to_dense() == [[5, 6]]


def test_scale():
    a = SparseMatrix.from_dense([[1, 0], [2, 3]])
    assert a.scale(3).to_dense() == [[3, 0], [6, 9]]
    z = a.scale(0)
    assert z.nnz() == 0 and z.shape == (2, 2)
    assert a.to_dense() == [[1, 0], [2, 3]]


def test_transpose():
    a = SparseMatrix.from_dense([[1, 0, 2], [0, 3, 0]])
    t = a.transpose()
    assert t.shape == (3, 2)
    assert t.to_dense() == [[1, 0], [0, 3], [2, 0]]
    assert t.transpose() == a


def test_matmul_basic():
    a = SparseMatrix.from_dense([[1, 2], [3, 4]])
    b = SparseMatrix.from_dense([[0, 1], [1, 0]])
    assert a.matmul(b).to_dense() == [[2, 1], [4, 3]]
    r = SparseMatrix.from_dense([[1, 2, 3]])
    c = SparseMatrix.from_dense([[1], [0], [2]])
    p = r.matmul(c)
    assert p.shape == (1, 1) and p.to_dense() == [[7]]


def test_matmul_cancelled_products_not_stored():
    a = SparseMatrix.from_dense([[1, 1]])
    b = SparseMatrix.from_dense([[2, 1], [-2, 1]])
    p = a.matmul(b)
    assert p.to_dense() == [[0, 2]]
    assert p.nnz() == 1
    assert p.items() == [((0, 1), 2)]


def test_matmul_shape_errors_and_identity():
    a = SparseMatrix.from_dense([[1, 2, 3]])
    with pytest.raises(ValueError):
        a.matmul(a)
    eye = SparseMatrix(3, 3, {(i, i): 1 for i in range(3)})
    assert a.matmul(eye) == a
    assert eye.matmul(a.transpose()) == a.transpose()


def test_equality_and_density():
    a = SparseMatrix(2, 2, {(0, 0): 1})
    assert a == SparseMatrix.from_dense([[1, 0], [0, 0]])
    assert a != SparseMatrix(2, 3, {(0, 0): 1})
    assert a != SparseMatrix(2, 2, {(0, 0): 2})
    assert a != "x"
    assert a.density() == pytest.approx(0.25)
    assert SparseMatrix(4, 5).density() == 0.0


def test_large_sparse_is_fast_enough():
    n = 2000
    a = SparseMatrix(n, n, {(i, (i * 7) % n): 1 for i in range(n)})
    p = a.matmul(a.transpose())
    assert p.nnz() == n
    assert all(v == 1 for _, v in p.items())
