import pytest

from giftcard import GiftCardBook, InsufficientFunds


def make():
    b = GiftCardBook()
    b.issue("A", 5000, "2026-01-01", valid_days=30)  # expires 2026-01-31
    return b


def test_issue_balance_and_unknown_card():
    b = make()
    assert b.balance("A", "2026-01-15") == 5000
    assert b.balance("A", "2026-01-01") == 5000
    with pytest.raises(KeyError):
        b.balance("Z", "2026-01-15")
    with pytest.raises(KeyError):
        b.top_up("Z", 100, "2026-01-02")
    with pytest.raises(KeyError):
        b.redeem("Z", 100, "2026-01-02")


def test_default_validity_is_365_days():
    b = GiftCardBook()
    b.issue("D", 1000, "2026-03-01")
    assert b.balance("D", "2027-03-01") == 1000
    assert b.balance("D", "2027-03-02") == 0


def test_expiry_day_is_inclusive():
    b = make()
    assert b.balance("A", "2026-01-31") == 5000
    assert b.balance("A", "2026-02-01") == 0
    assert b.redeem("A", 1000, "2026-01-31") == [("2026-01-31", 1000)]
    with pytest.raises(InsufficientFunds):
        b.redeem("A", 1, "2026-02-01")


def test_validation_errors():
    b = make()
    with pytest.raises(ValueError):
        b.issue("A", 100, "2026-01-02")
    with pytest.raises(ValueError):
        b.issue("B", 0, "2026-01-02")
    with pytest.raises(KeyError):
        b.balance("B", "2026-01-02")
    with pytest.raises(ValueError):
        b.top_up("A", -5, "2026-01-02")
    with pytest.raises(ValueError):
        b.redeem("A", 0, "2026-01-02")
    assert issubclass(InsufficientFunds, ValueError)
    assert b.balance("A", "2026-01-02") == 5000


def test_redeem_uses_earliest_expiry_first():
    b = GiftCardBook()
    b.issue("A", 3000, "2026-01-01", valid_days=90)   # expires 2026-04-01
    b.top_up("A", 2000, "2026-01-10", valid_days=10)  # expires 2026-01-20
    assert b.redeem("A", 1500, "2026-01-12") == [("2026-01-20", 1500)]
    assert b.balance("A", "2026-01-12") == 3500
    assert b.redeem("A", 1000, "2026-01-12") == [("2026-01-20", 500), ("2026-04-01", 500)]


def test_redeem_spans_buckets_ties_by_creation_order():
    b = GiftCardBook()
    b.issue("A", 1000, "2026-01-01", valid_days=20)    # 2026-01-21
    b.top_up("A", 700, "2026-01-05", valid_days=16)    # 2026-01-21
    b.top_up("A", 400, "2026-01-02", valid_days=10)    # 2026-01-12, created last
    r = b.redeem("A", 1800, "2026-01-06")
    assert r == [("2026-01-12", 400), ("2026-01-21", 1000), ("2026-01-21", 400)]
    assert b.balance("A", "2026-01-06") == 300


def test_redeem_is_atomic_on_insufficient_funds():
    b = make()
    b.top_up("A", 1000, "2026-01-05", valid_days=100)
    assert b.balance("A", "2026-01-06") == 6000
    with pytest.raises(InsufficientFunds):
        b.redeem("A", 6001, "2026-01-06")
    assert b.balance("A", "2026-01-06") == 6000
    assert sum(p for _, p in b.redeem("A", 6000, "2026-01-06")) == 6000
    assert b.balance("A", "2026-01-06") == 0


def test_expired_bucket_not_usable_other_bucket_is():
    b = make()
    b.top_up("A", 500, "2026-02-01", valid_days=28)  # expires 2026-03-01
    assert b.balance("A", "2026-02-05") == 500
    with pytest.raises(InsufficientFunds):
        b.redeem("A", 600, "2026-02-05")
    assert b.redeem("A", 500, "2026-02-05") == [("2026-03-01", 500)]
    assert b.balance("A", "2026-02-05") == 0


def test_expiring_report_window_inclusive():
    b = GiftCardBook()
    b.issue("A", 1000, "2026-01-01", valid_days=10)   # 2026-01-11
    b.top_up("A", 300, "2026-01-01", valid_days=40)   # 2026-02-10
    b.issue("B", 700, "2026-01-01", valid_days=20)    # 2026-01-21
    b.issue("C", 900, "2026-01-01", valid_days=5)     # 2026-01-06
    assert b.expiring("2026-01-08", 3) == {"A": 1000}
    assert b.expiring("2026-01-08", 13) == {"A": 1000, "B": 700}
    assert b.expiring("2026-01-08", 0) == {}
    assert b.expiring("2026-01-11", 0) == {"A": 1000}
    b.redeem("A", 1000, "2026-01-08")
    assert b.expiring("2026-01-08", 5) == {}


def test_purge_expired_returns_forfeited_amount():
    b = GiftCardBook()
    b.issue("A", 1000, "2026-01-01", valid_days=10)
    b.top_up("A", 300, "2026-01-01", valid_days=40)
    b.issue("B", 700, "2026-01-01", valid_days=20)
    assert b.purge_expired("2026-01-11") == 0
    assert b.purge_expired("2026-01-12") == 1000
    assert b.purge_expired("2026-01-12") == 0
    assert b.purge_expired("2026-03-01") == 1000
    assert b.balance("A", "2026-01-01") == 0
    assert b.balance("B", "2026-01-01") == 0
