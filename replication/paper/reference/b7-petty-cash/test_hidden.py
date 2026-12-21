import pytest

from pettycash import PettyCash, MAX_VOUCHER, NO_RECEIPT_LIMIT


def test_constants():
    assert MAX_VOUCHER == 50000
    assert NO_RECEIPT_LIMIT == 2000


def test_numbers_and_cash():
    p = PettyCash(100000)
    assert p.spend(1500, "taxi") == "PC-0001"
    assert p.spend(2500, "office", "pens") == "PC-0002"
    assert p.cash_on_hand() == 96000


def test_invalid_spend_does_not_consume_number():
    p = PettyCash(100000)
    for bad in (0, -5, 10.5, MAX_VOUCHER + 1):
        with pytest.raises(ValueError):
            p.spend(bad, "x")
    with pytest.raises(ValueError):
        p.spend(2001, "x", receipt=False)
    assert p.spend(100, "x") == "PC-0001"
    assert p.cash_on_hand() == 99900


def test_no_receipt_limit_inclusive():
    p = PettyCash(100000)
    assert p.spend(2000, "snacks", receipt=False) == "PC-0001"
    assert p.voucher("PC-0001")["receipt"] is False
    assert p.spend(2000, "snacks", receipt=True) == "PC-0002"


def test_max_voucher_inclusive_and_cash_limit():
    p = PettyCash(60000)
    assert p.spend(50000, "repair") == "PC-0001"
    with pytest.raises(ValueError):
        p.spend(10001, "x")
    assert p.spend(10000, "x") == "PC-0002"
    assert p.cash_on_hand() == 0
    with pytest.raises(ValueError):
        p.spend(1, "x")


def test_void_returns_cash_and_number_not_reused():
    p = PettyCash(100000)
    a = p.spend(3000, "a")
    p.spend(1000, "b")
    p.void(a)
    assert p.cash_on_hand() == 99000
    assert p.voucher(a)["status"] == "void"
    assert p.spend(500, "c") == "PC-0003"


def test_void_errors():
    p = PettyCash(100000)
    a = p.spend(3000, "a")
    p.void(a)
    with pytest.raises(ValueError):
        p.void(a)
    with pytest.raises(KeyError):
        p.void("PC-0099")
    b = p.spend(1000, "b")
    p.replenish()
    with pytest.raises(ValueError):
        p.void(b)
    assert p.voucher(b)["status"] == "reimbursed"


def test_needs_replenish_threshold():
    p = PettyCash(100000)
    assert not p.needs_replenish()
    p.spend(40000, "a")
    p.spend(30000, "b")
    p.spend(9999, "c")
    assert p.cash_on_hand() == 20001
    assert not p.needs_replenish()
    p.spend(1, "d")
    assert p.cash_on_hand() == 20000
    assert p.needs_replenish()
    p.spend(1, "e")
    assert p.needs_replenish()


def test_replenish_skips_void_and_restores():
    p = PettyCash(100000)
    a = p.spend(3000, "taxi")
    b = p.spend(1200, "meals")
    c = p.spend(800, "taxi")
    p.void(b)
    r = p.replenish()
    assert r == {"amount": 3800, "by_category": {"taxi": 3800}, "vouchers": [a, c]}
    assert p.cash_on_hand() == 100000
    assert p.voucher(b)["status"] == "void"
    assert p.voucher(a)["status"] == "reimbursed"


def test_replenish_empty_and_second_cycle():
    p = PettyCash(50000)
    assert p.replenish() == {"amount": 0, "by_category": {}, "vouchers": []}
    p.spend(100, "a")
    p.replenish()
    assert p.replenish() == {"amount": 0, "by_category": {}, "vouchers": []}
    n = p.spend(250, "b", "second")
    assert n == "PC-0002"
    r = p.replenish()
    assert r["amount"] == 250 and r["vouchers"] == ["PC-0002"]


def test_statement_order_and_copies():
    p = PettyCash(100000)
    p.spend(100, "a", "n1")
    p.spend(200, "b", "n2", receipt=False)
    s = p.statement()
    assert [v["number"] for v in s] == ["PC-0001", "PC-0002"]
    assert s[1] == {"number": "PC-0002", "amount": 200, "category": "b", "note": "n2",
                    "receipt": False, "status": "open"}
    s[0]["amount"] = 999999
    assert p.voucher("PC-0001")["amount"] == 100


def test_bad_imprest():
    with pytest.raises(ValueError):
        PettyCash(0)
    with pytest.raises(ValueError):
        PettyCash(-1)
