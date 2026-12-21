import pytest

from loyalty import Account, points_for, process, statement


def test_points_for_floor():
    assert points_for(0) == 0
    assert points_for(99) == 0
    assert points_for(100) == 1
    assert points_for(2599) == 25


def test_negative_amount():
    with pytest.raises(ValueError):
        points_for(-1)


def test_earn_and_balance():
    a = Account("ann")
    assert a.earn(1250) == 12
    assert a.earn(5000) == 50
    assert a.balance() == 62
    assert a.lifetime_earned() == 62


def test_redeem():
    a = Account("bob")
    a.earn(10000)
    assert a.redeem(30) == 70
    assert a.redeemed() == 30
    assert a.lifetime_earned() == 100
    with pytest.raises(ValueError):
        a.redeem(71)
    with pytest.raises(ValueError):
        a.redeem(0)


def test_statement_and_process():
    res = process([("ann", 1000), ("bob", 250), ("ann", 550)])
    assert res["ann"]["earned"] == 15
    assert res["ann"]["balance"] == 15
    assert res["bob"]["earned"] == 2
    assert res["ann"]["customer"] == "ann"
    a = Account("c")
    a.earn(500)
    a.redeem(2)
    s = statement(a)
    assert (s["earned"], s["redeemed"], s["balance"]) == (5, 2, 3)
