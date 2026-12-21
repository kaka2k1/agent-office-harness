import pytest

from budgetctl import Budget, approver_for


def make():
    return Budget({"ops": 1000000, "it": 500000, "hr": 0})


def test_available_and_commit():
    b = make()
    b.commit("ops", 300000, "PO-1")
    assert b.available("ops") == 700000
    assert b.summary("ops") == {"allocation": 1000000, "committed": 300000, "spent": 0, "available": 700000}
    b.commit("ops", 700000, "PO-2")
    assert b.available("ops") == 0


def test_commit_errors_change_nothing():
    b = make()
    b.commit("it", 100000, "PO-1")
    for args in [("it", 0, "X"), ("it", -5, "X"), ("it", 1.5, "X"), ("it", 400001, "X"), ("it", 10, "PO-1")]:
        with pytest.raises(ValueError):
            b.commit(*args)
    with pytest.raises(KeyError):
        b.commit("nope", 10, "Y")
    assert b.summary("it")["committed"] == 100000
    b.commit("it", 400000, "X")
    assert b.available("it") == 0


def test_invoice_under_commitment_releases_remainder():
    b = make()
    b.commit("ops", 300000, "PO-1")
    b.invoice("PO-1", 250000)
    assert b.summary("ops") == {"allocation": 1000000, "committed": 0, "spent": 250000, "available": 750000}
    assert b.open_commitments("ops") == []


def test_invoice_over_commitment_within_tolerance():
    b = make()
    b.commit("ops", 200000, "PO-1")
    b.invoice("PO-1", 210000)
    assert b.summary("ops") == {"allocation": 1000000, "committed": 0, "spent": 210000, "available": 790000}


def test_invoice_tolerance_boundary_integer_math():
    b = make()
    b.commit("ops", 100, "PO-1")
    b.commit("ops", 101, "PO-2")
    b.invoice("PO-1", 105)
    with pytest.raises(ValueError):
        b.invoice("PO-2", 107)
    assert b.summary("ops")["committed"] == 101
    b.invoice("PO-2", 106)
    assert b.summary("ops")["spent"] == 211
    assert b.summary("ops")["committed"] == 0


def test_invoice_errors():
    b = make()
    b.commit("ops", 1000, "PO-1")
    with pytest.raises(ValueError):
        b.invoice("PO-1", 0)
    with pytest.raises(ValueError):
        b.invoice("PO-1", 1051)
    with pytest.raises(KeyError):
        b.invoice("PO-9", 10)
    b.invoice("PO-1", 1000)
    with pytest.raises(ValueError):
        b.invoice("PO-1", 1000)
    with pytest.raises(ValueError):
        b.cancel("PO-1")
    assert b.summary("ops")["spent"] == 1000


def test_cancel_releases_and_ref_not_reusable():
    b = make()
    b.commit("it", 200000, "PO-1")
    b.cancel("PO-1")
    assert b.available("it") == 500000
    with pytest.raises(ValueError):
        b.cancel("PO-1")
    with pytest.raises(ValueError):
        b.invoice("PO-1", 5)
    with pytest.raises(ValueError):
        b.commit("it", 1, "PO-1")
    with pytest.raises(KeyError):
        b.cancel("nope")


def test_open_commitments_order():
    b = make()
    b.commit("ops", 10, "A")
    b.commit("it", 20, "B")
    b.commit("ops", 30, "C")
    b.commit("ops", 40, "D")
    b.cancel("C")
    assert b.open_commitments("ops") == [("A", 10), ("D", 40)]
    assert b.open_commitments("it") == [("B", 20)]
    assert b.open_commitments("hr") == []


def test_transfer_limited_by_available():
    b = make()
    b.commit("ops", 600000, "PO-1")
    b.invoice("PO-1", 100000)
    b.commit("ops", 300000, "PO-2")
    assert b.available("ops") == 600000
    with pytest.raises(ValueError):
        b.transfer("ops", "it", 600001)
    b.transfer("ops", "it", 600000)
    assert b.summary("ops") == {"allocation": 400000, "committed": 300000, "spent": 100000, "available": 0}
    assert b.summary("it")["allocation"] == 1100000


def test_transfer_commit_blocks_even_if_allocation_would_cover():
    b = Budget({"a": 1000, "b": 0})
    b.commit("a", 900, "X")
    with pytest.raises(ValueError):
        b.transfer("a", "b", 101)
    b.transfer("a", "b", 100)
    assert b.summary("a")["available"] == 0


def test_transfer_errors_atomic():
    b = make()
    with pytest.raises(KeyError):
        b.transfer("ops", "nope", 10)
    with pytest.raises(KeyError):
        b.transfer("nope", "ops", 10)
    for amt in (0, -1, 2.5):
        with pytest.raises(ValueError):
            b.transfer("ops", "it", amt)
    with pytest.raises(ValueError):
        b.transfer("ops", "ops", 10)
    assert b.summary("ops")["allocation"] == 1000000
    assert b.summary("it")["allocation"] == 500000


def test_approver_for_boundaries():
    assert approver_for(1) == "manager"
    assert approver_for(100000) == "manager"
    assert approver_for(100001) == "director"
    assert approver_for(1000000) == "director"
    assert approver_for(1000001) == "cfo"
    assert approver_for(5000, limits=((5000, "lead"), (9000, "head"))) == "lead"
    assert approver_for(5001, limits=((5000, "lead"), (9000, "head"))) == "head"
    assert approver_for(9001, limits=((5000, "lead"), (9000, "head"))) == "cfo"
    for bad in (0, -1, 1.5):
        with pytest.raises(ValueError):
            approver_for(bad)
