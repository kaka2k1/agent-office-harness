import pytest

from poamend import PurchaseOrder


def make(approved=True):
    po = PurchaseOrder([("bolt", 100, 50), ("nut", 200, 20), ("washer", 50, 10)])
    if approved:
        po.approve()
    return po


def test_new_po():
    po = make(approved=False)
    assert po.status == "draft" and po.rev == 0
    assert po.total() == 5000 + 4000 + 500
    assert [ln["line_no"] for ln in po.lines()] == [1, 2, 3]
    assert po.lines()[0] == {"line_no": 1, "sku": "bolt", "qty": 100, "price": 50, "received": 0}
    assert po.history() == []
    for bad in ([], [("x", 0, 5)], [("x", 1, -5)], [("x", 1.5, 5)]):
        with pytest.raises(ValueError):
            PurchaseOrder(bad)


def test_status_workflow_and_history():
    po = make(approved=False)
    with pytest.raises(ValueError):
        po.receive(1, 1)
    po.approve()
    assert po.status == "approved"
    assert po.history() == [{"rev": 0, "total": 9500}]
    with pytest.raises(ValueError):
        po.approve()
    po.receive(1, 40)
    assert po.status == "partial"
    po.receive(1, 60)
    po.receive(2, 200)
    assert po.status == "partial"
    po.receive(3, 50)
    assert po.status == "closed"
    with pytest.raises(ValueError):
        po.receive(3, 1)
    with pytest.raises(ValueError):
        po.amend([("qty", 1, 100)])


def test_receive_validation():
    po = make()
    for bad in (0, -1, 101, 1.5):
        with pytest.raises(ValueError):
            po.receive(1, bad)
    with pytest.raises(KeyError):
        po.receive(9, 1)
    assert po.lines()[0]["received"] == 0 and po.status == "approved"


def test_amend_qty_price_and_rev():
    po = make()
    assert po.amend([("qty", 1, 105), ("price", 2, 21)]) == 1
    assert po.rev == 1
    assert po.total() == 105 * 50 + 200 * 21 + 500
    assert po.amend([("qty", 3, 40)]) == 2
    assert po.history() == [{"rev": 0, "total": 9500}, {"rev": 1, "total": 9950}, {"rev": 2, "total": 9850}]
    assert po.status == "approved"


def test_amend_rev_counts_calls_not_changes():
    po = make()
    po.amend([("qty", 1, 90), ("qty", 2, 190), ("qty", 3, 40), ("price", 1, 49)])
    assert po.rev == 1
    assert len(po.history()) == 2


def test_amend_restrictions_after_receipt():
    po = make()
    po.receive(1, 30)
    with pytest.raises(ValueError):
        po.amend([("price", 1, 60)])
    with pytest.raises(ValueError):
        po.amend([("remove", 1)])
    with pytest.raises(ValueError):
        po.amend([("qty", 1, 29)])
    assert po.amend([("qty", 1, 30)]) == 1
    assert po.status == "partial"
    po.amend([("price", 2, 21)])
    assert po.rev == 2


def test_amend_atomic_on_failure():
    po = make()
    before = (po.lines(), po.total(), po.rev, po.status, po.history())
    with pytest.raises(ValueError):
        po.amend([("qty", 1, 150), ("add", "gasket", 10, 5), ("qty", 2, 0)])
    with pytest.raises(KeyError):
        po.amend([("qty", 1, 150), ("remove", 2), ("qty", 2, 5)])
    with pytest.raises(ValueError):
        po.amend([("price", 1, 1), ("explode", 3)])
    assert (po.lines(), po.total(), po.rev, po.status, po.history()) == before
    po.amend([("add", "gasket", 10, 5)])
    assert [ln["line_no"] for ln in po.lines()] == [1, 2, 3, 4]


def test_line_numbers_never_reused():
    po = make()
    po.amend([("remove", 3)])
    po.amend([("add", "gasket", 10, 5)])
    assert [ln["line_no"] for ln in po.lines()] == [1, 2, 4]
    po.amend([("remove", 4), ("add", "pin", 5, 5)])
    assert [ln["line_no"] for ln in po.lines()] == [1, 2, 5]
    with pytest.raises(KeyError):
        po.amend([("qty", 3, 5)])


def test_failed_amend_does_not_burn_line_number():
    po = make()
    with pytest.raises(ValueError):
        po.amend([("add", "gasket", 10, 5), ("qty", 1, 0)])
    po.amend([("add", "pin", 1, 1)])
    assert [ln["line_no"] for ln in po.lines()][-1] == 4


def test_same_call_add_then_modify_and_remove_last_line():
    po = make()
    po.amend([("add", "gasket", 10, 5), ("qty", 4, 20)])
    assert po.lines()[-1] == {"line_no": 4, "sku": "gasket", "qty": 20, "price": 5, "received": 0}
    po.amend([("remove", 1), ("remove", 2), ("remove", 3)])
    assert [ln["line_no"] for ln in po.lines()] == [4]
    with pytest.raises(ValueError):
        po.amend([("remove", 4)])


def test_reapproval_threshold_inclusive_integer():
    po = make()
    assert po.total() == 9500
    po.amend([("add", "x", 1, 1050)])           # 10550 = +11.05% -> reapproval
    assert po.status == "reapproval"
    po2 = make()
    po2.amend([("add", "x", 1, 950)])           # 10450 = exactly +10% -> not
    assert po2.status == "approved"
    po3 = make()
    po3.amend([("add", "x", 1, 951)])
    assert po3.status == "reapproval"


def test_reapproval_blocks_and_resets_baseline():
    po = make()
    po.amend([("add", "x", 1, 2000)])
    assert po.status == "reapproval"
    with pytest.raises(ValueError):
        po.receive(1, 1)
    with pytest.raises(ValueError):
        po.amend([("qty", 1, 90)])
    po.approve()
    assert po.status == "approved"
    assert po.history()[0] == {"rev": 0, "total": 9500}
    assert len(po.history()) == 2
    po.amend([("qty", 1, 110)])     # 12000 vs new approved baseline 11500 -> within 10%
    assert po.status == "approved"
    po.receive(1, 5)


def test_baseline_is_last_approval_not_previous_revision():
    po = make()
    for _ in range(3):
        po.amend([("price", 1, 51)])
    po.amend([("qty", 1, 100), ("price", 1, 50)])
    steps = []
    for q in (105, 110, 115):
        po.amend([("price", 1, 50), ("qty", 1, q)])
        steps.append(po.status)
    # total after q=105: 9750 (+2.6%), 110: 10000 (+5.3%), 115: 10250 (+7.9%) -> all fine vs approved 9500
    assert steps == ["approved", "approved", "approved"]
    po.amend([("qty", 1, 120)])     # 10500 (+10.5%)
    assert po.status == "reapproval"


def test_amend_can_close_order_and_open_value():
    po = make()
    po.receive(1, 100)
    po.receive(2, 150)
    po.receive(3, 50)
    assert po.status == "partial"
    assert po.open_value() == 50 * 20
    po.amend([("qty", 2, 150)])
    assert po.status == "closed"
    assert po.open_value() == 0
    po2 = make()
    po2.receive(1, 10)
    assert po2.open_value() == 90 * 50 + 200 * 20 + 50 * 10


def test_amend_validation_errors():
    po = make()
    for ch in ([], [("qty", 1, 0)], [("qty", 1, 2.5)], [("price", 1, -1)], [("add", "z", 0, 5)], [("add", "z", 1, -5)],
               [("frobnicate",)]):
        with pytest.raises(ValueError):
            po.amend(ch)
    with pytest.raises(KeyError):
        po.amend([("price", 7, 1)])
    with pytest.raises(KeyError):
        po.amend([("remove", 7)])
    draft = make(approved=False)
    with pytest.raises(ValueError):
        draft.amend([("qty", 1, 5)])
    assert po.rev == 0
