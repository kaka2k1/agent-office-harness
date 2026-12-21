import pytest

from cashdesk import format_cents, format_signed, receipt, round_cash, settle


@pytest.mark.parametrize("cents,expected", [
    (0, 0), (1, 0), (2, 0), (3, 5), (4, 5), (5, 5), (6, 5), (7, 5), (8, 10), (99, 100), (1002, 1000), (1003, 1005),
])
def test_round_cash_step5(cents, expected):
    assert round_cash(cents) == expected


def test_round_cash_ties_go_up_for_even_steps():
    assert [round_cash(c, 10) for c in (4, 5, 14, 15, 25, 35)] == [0, 10, 10, 20, 30, 40]
    assert [round_cash(c, 20) for c in (9, 10, 30, 50)] == [0, 20, 40, 60]
    assert round_cash(123, 1) == 123


def test_round_cash_negative_is_symmetric():
    assert round_cash(-3) == -5
    assert round_cash(-2) == 0
    assert round_cash(-8) == -10
    assert [round_cash(c, 10) for c in (-5, -15, -25, -14)] == [-10, -20, -30, -10]


def test_round_cash_step_validation():
    with pytest.raises(ValueError):
        round_cash(10, 0)
    with pytest.raises(ValueError):
        round_cash(10, -5)


def test_all_cash_rounds_the_total():
    r = settle(1003, [{"type": "cash", "amount": 2000}])
    assert r["cash_due"] == 1005 and r["rounding"] == 2 and r["change"] == 995 and r["tendered"] == 2000
    r = settle(1002, [{"type": "cash", "amount": 1000}])
    assert r["cash_due"] == 1000 and r["rounding"] == -2 and r["change"] == 0


def test_rounding_applies_to_remaining_after_noncash():
    r = settle(1003, [{"type": "card", "amount": 502}, {"type": "cash", "amount": 500}])
    assert r == {"total": 1003, "noncash": 502, "remaining": 501, "cash_due": 500, "rounding": -1,
                 "tendered": 500, "change": 0}
    r = settle(1003, [{"type": "voucher", "amount": 500}, {"type": "cash", "amount": 600}])
    assert r["remaining"] == 503 and r["cash_due"] == 505 and r["rounding"] == 2 and r["change"] == 95


def test_multiple_cash_tenders_are_summed():
    r = settle(1500, [{"type": "cash", "amount": 1000}, {"type": "cash", "amount": 600}])
    assert r["tendered"] == 1600 and r["change"] == 100 and r["cash_due"] == 1500


def test_noncash_exact_total_has_no_rounding():
    r = settle(1003, [{"type": "card", "amount": 1003}])
    assert r["cash_due"] == 0 and r["rounding"] == 0 and r["tendered"] == 0 and r["change"] == 0


def test_tiny_remainder_can_be_waived_without_cash():
    r = settle(1003, [{"type": "voucher", "amount": 1001}])
    assert r["remaining"] == 2 and r["cash_due"] == 0 and r["rounding"] == -2 and r["change"] == 0


def test_settle_errors():
    with pytest.raises(ValueError):
        settle(1003, [{"type": "card", "amount": 500}, {"type": "cash", "amount": 500}])   # needs 505
    with pytest.raises(ValueError):
        settle(1003, [])
    with pytest.raises(ValueError):
        settle(1000, [{"type": "card", "amount": 1001}])
    with pytest.raises(ValueError):
        settle(1000, [{"type": "crypto", "amount": 1000}])
    with pytest.raises(ValueError):
        settle(-1, [])
    with pytest.raises(ValueError):
        settle(100, [{"type": "cash", "amount": -5}, {"type": "cash", "amount": 500}])


def test_receipt_lines():
    r = settle(1003, [{"type": "card", "amount": 500}, {"type": "cash", "amount": 600}])
    assert receipt(r) == ["TOTAL 10.03", "NON-CASH 5.00", "ROUNDING +0.02", "CASH DUE 5.05", "TENDERED 6.00", "CHANGE 0.95"]
    r = settle(1000, [{"type": "cash", "amount": 2000}])
    assert receipt(r) == ["TOTAL 10.00", "CASH DUE 10.00", "TENDERED 20.00", "CHANGE 10.00"]
    r = settle(1002, [{"type": "cash", "amount": 1000}])
    assert receipt(r) == ["TOTAL 10.02", "ROUNDING -0.02", "CASH DUE 10.00", "TENDERED 10.00", "CHANGE 0.00"]


def test_format_helpers():
    assert [format_cents(c) for c in (0, 5, 123456, -5, -150)] == ["0.00", "0.05", "1234.56", "-0.05", "-1.50"]
    assert [format_signed(c) for c in (0, 2, -2, 150)] == ["+0.00", "+0.02", "-0.02", "+1.50"]
