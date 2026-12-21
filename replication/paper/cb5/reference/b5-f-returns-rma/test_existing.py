from returns import batch_summary, process_return, refund_amount, refund_by_sku, refundable

A = {"sku": "A", "category": "toys", "price_cents": 1999, "qty": 2, "condition": "new"}
B = {"sku": "B", "category": "electronics", "price_cents": 5000, "qty": 1, "condition": "opened"}
C = {"sku": "C", "category": "toys", "price_cents": 700, "qty": 1, "final_sale": True}


def test_refundable_window_inclusive():
    assert refundable(A, 30) and not refundable(A, 31)
    assert refundable(A, 0) and not refundable(A, -1)
    assert refundable(A, 45, window=60)
    assert not refundable(C, 1)


def test_refund_amount():
    assert refund_amount(A, 10) == 3998
    assert refund_amount(A, 31) == 0
    assert refund_amount(C, 1) == 0


def test_process_return():
    r = process_return([A, B, C], 10)
    assert r["refund_cents"] == 8998 and r["refunded"] == ["A", "B"] and r["rejected"] == ["C"]


def test_batch_summary():
    returns = [{"id": 1, "days_since": 5, "items": [A, B]}, {"id": 2, "days_since": 40, "items": [A, C]}]
    s = batch_summary(returns)
    assert s["orders"] == 2 and s["refund_cents"] == 8998 and s["rejected_items"] == 2


def test_refund_by_sku():
    assert refund_by_sku([A, B, C], 10) == {"A": 3998, "B": 5000, "C": 0}
    assert refund_by_sku([A, A], 10) == {"A": 7996}
    assert list(refund_by_sku([B, A], 40)) == ["B", "A"] and refund_by_sku([B, A], 40) == {"B": 0, "A": 0}
