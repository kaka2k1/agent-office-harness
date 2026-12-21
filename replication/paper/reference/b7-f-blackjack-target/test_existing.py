import pytest

import blackjack as m


def test_card_and_hand_values():
    assert [m.card_value(r) for r in ("2", "9", "10", "J", "Q", "K", "A")] == [2, 9, 10, 10, 10, 10, 11]
    with pytest.raises(ValueError):
        m.card_value("1")
    assert m.hand_value(["A", "K"]) == 21
    assert m.hand_value(["A", "A", "9"]) == 21
    assert m.hand_value(["A", "K", "5"]) == 16
    assert m.hand_value(["K", "Q", "5"]) == 25
    assert m.hand_value([]) == 0


def test_soft_bust_blackjack():
    assert m.is_soft(["A", "6"]) and not m.is_soft(["A", "6", "K"]) and not m.is_soft(["9", "7"])
    assert m.is_bust(["K", "Q", "2"]) and not m.is_bust(["K", "Q", "A"])
    assert m.is_blackjack(["A", "10"]) and not m.is_blackjack(["7", "7", "7"])


def test_dealer_and_compare():
    assert m.dealer_should_hit(["10", "6"]) and not m.dealer_should_hit(["10", "7"]) and not m.dealer_should_hit(["A", "6"])
    assert m.compare(["10", "9"], ["10", "8"]) == "player"
    assert m.compare(["10", "8"], ["10", "8"]) == "push"
    assert m.compare(["K", "Q", "5"], ["K", "Q", "6"]) == "dealer"
    assert m.compare(["K", "5"], ["K", "Q", "6"]) == "player"
    assert m.compare(["A", "K"], ["7", "7", "7"]) == "player"
    assert m.compare(["A", "K"], ["A", "Q"]) == "push"
    assert m.compare(["7", "7", "7"], ["A", "Q"]) == "dealer"


def test_settle():
    assert m.settle(10, ["A", "K"], ["9", "8"]) == 15
    assert m.settle(5, ["A", "K"], ["9", "8"]) == 7
    assert m.settle(10, ["10", "9"], ["10", "8"]) == 10
    assert m.settle(10, ["10", "7"], ["10", "8"]) == -10
    assert m.settle(10, ["10", "8"], ["10", "8"]) == 0
