import pytest

import blackjack as m

FIVE = ["2", "3", "2", "4", "2"]      # five cards, total 13


def test_default_behaviour_unchanged():
    assert m.hand_value(["A", "A", "9"]) == 21
    assert m.is_soft(["A", "6"]) and not m.is_soft(["A", "K", "5"])
    assert m.is_blackjack(["A", "K"]) and not m.is_blackjack(["7", "7", "7"])
    assert m.compare(["K", "Q", "5"], ["K", "Q", "6"]) == "dealer"
    assert m.compare(FIVE, ["K", "9"]) == "dealer"
    assert m.settle(5, ["A", "K"], ["9", "8"]) == 7
    assert m.dealer_should_hit(["10", "6"]) and not m.dealer_should_hit(["A", "6"])


def test_target_changes_bust_and_ace_reduction():
    assert m.hand_value(["K", "Q", "5"], 31) == 25 and not m.is_bust(["K", "Q", "5"], 31)
    assert m.is_bust(["K", "Q", "5"], target=21)
    assert m.hand_value(["A", "K", "K"], 31) == 31            # ace stays 11
    assert m.hand_value(["A", "K", "K", "2"], 31) == 23       # now it has to drop to 1
    assert m.hand_value(["A", "9"], 15) == 10                 # 20 > 15 -> the ace is 1
    assert m.hand_value(["A", "A", "3"], 15) == 15 and m.is_soft(["A", "A", "3"], 15)
    assert m.hand_value(["A", "A", "3", "K"], 15) == 15 and not m.is_soft(["A", "A", "3", "K"], 15)
    assert m.is_soft(["A", "3"], 15) and m.hand_value(["A", "3"], 15) == 14
    assert m.is_bust(["K", "K", "K", "2"], 31) and not m.is_bust(["K", "K", "K", "A"], 31)


def test_blackjack_needs_two_cards_and_exact_target():
    assert m.is_blackjack(["A", "K"], 21)
    assert not m.is_blackjack(["A", "K"], 31)
    assert not m.is_blackjack(["A", "K", "10"], 31)
    assert m.is_blackjack(["A", "4"], 15)
    assert not m.is_blackjack(["A", "5"], 15) and not m.is_blackjack(["A", "3"], 15)
    assert m.is_blackjack(["K", "5"], target=15)


def test_dealer_stands_at_target_minus_four():
    assert m.dealer_should_hit(["10", "6"]) and not m.dealer_should_hit(["10", "7"])
    assert m.dealer_should_hit(["10", "10", "6"], 31) and not m.dealer_should_hit(["10", "10", "7"], 31)
    assert not m.dealer_should_hit(["10", "10", "7"], target=31)
    assert m.dealer_should_hit(["10", "4"], 19) and not m.dealer_should_hit(["10", "5"], 19)


def test_hit_soft_only_on_soft_stand_total():
    assert not m.dealer_should_hit(["A", "6"])
    assert m.dealer_should_hit(["A", "6"], 21, True)
    assert m.dealer_should_hit(["A", "2", "4"], hit_soft=True)       # soft 17 from three cards
    assert not m.dealer_should_hit(["10", "7"], 21, True)             # hard 17
    assert not m.dealer_should_hit(["A", "7"], 21, True)              # soft 18
    assert not m.dealer_should_hit(["A", "6", "10"], 21, True)        # the ace is 1 now: hard 17
    assert not m.dealer_should_hit(["A", "5", "5", "6"], hit_soft=True)
    assert m.dealer_should_hit(["10", "5"], hit_soft=True)
    assert m.dealer_should_hit(["A", "10"], 31, True)                 # soft 21 < 27
    assert m.dealer_should_hit(["A", "6", "K"], 31, True)             # soft 27 == target - 4
    assert not m.dealer_should_hit(["A", "6", "K"], 31)
    assert not m.dealer_should_hit(["A", "6", "K", "K"], 31, True)    # hard 27


def test_compare_with_target():
    assert m.compare(["K", "Q", "5"], ["K", "Q", "6"], 31) == "dealer"       # 25 < 26
    assert m.compare(["K", "Q", "6"], ["K", "Q", "5"], 31) == "player"
    assert m.compare(["K", "Q", "K"], ["K", "Q", "6"], 31) == "player"       # 30 vs 26
    assert m.compare(["K", "K", "K", "2"], ["K", "K", "K", "3"], 31) == "dealer"   # both bust: player loses
    assert m.compare(["K", "5"], ["K", "K", "K", "2"], 31) == "player"
    assert m.compare(["A", "4"], ["5", "4", "6"], 15) == "player"            # natural vs 15 in three cards
    assert m.compare(["A", "4"], ["K", "5"], target=15) == "push"            # two naturals


def test_charlie_beats_non_natural_dealer():
    assert m.compare(FIVE, ["K", "9"], 21, 5) == "player"
    assert m.compare(FIVE, ["K", "9"], charlie=5) == "player"
    assert m.compare(FIVE, ["K", "9"], charlie=6) == "dealer"
    assert m.compare(FIVE, ["7", "7", "7"], charlie=5) == "player"           # beats a 21 in three cards
    assert m.compare(["A", "A", "A", "A", "2", "2"], ["K", "9"], 21, 5) == "player"   # more than n cards
    assert m.compare(["2", "3", "2"], ["K", "9"], charlie=4) == "dealer"
    assert m.compare(["2", "3", "4"], ["K", "9"], charlie=3) == "player"


def test_charlie_priority_rules():
    assert m.compare(["K", "5", "3", "2", "2"], ["K", "9"], 21, 5) == "dealer"        # 22: busted
    assert m.compare(["K", "5", "3", "2", "2"], ["K", "K", "5"], 21, 5) == "dealer"   # both bust, player loses
    assert m.compare(FIVE, ["A", "K"], 21, 5) == "dealer"                              # dealer natural wins
    assert m.compare(FIVE, ["K", "K", "5"], 21, 5) == "player"                         # dealer bust
    assert m.compare(["A", "K"], ["9", "8"], 21, 3) == "player"


def test_charlie_validation():
    for bad in (0, 1, 2):
        with pytest.raises(ValueError):
            m.compare(FIVE, ["K", "9"], 21, bad)
        with pytest.raises(ValueError):
            m.settle(10, FIVE, ["K", "9"], charlie=bad)
    assert m.compare(["2", "3", "4"], ["K", "9"], charlie=3) == "player"


def test_settle_payout_ratio():
    nat, dealer = ["A", "K"], ["9", "8"]
    assert m.settle(10, nat, dealer) == 15
    assert m.settle(10, nat, dealer, payout=(2, 1)) == 20
    assert m.settle(10, nat, dealer, 21, None, (6, 5)) == 12
    assert m.settle(5, nat, dealer, payout=(3, 2)) == 7
    assert m.settle(5, nat, dealer, payout=(6, 5)) == 6
    assert m.settle(5, nat, dealer, payout=(1, 1)) == 5
    assert m.settle(10, nat, ["7", "7", "7"], payout=(2, 1)) == 20      # natural beats 21 in three cards
    assert m.settle(10, nat, ["A", "Q"], payout=(2, 1)) == 0            # two naturals push
    for bad in ((0, 1), (3, 0), (-3, 2)):
        with pytest.raises(ValueError):
            m.settle(10, nat, dealer, payout=bad)


def test_settle_charlie_and_target():
    assert m.settle(10, FIVE, ["K", "9"], charlie=5) == 10
    assert m.settle(10, FIVE, ["K", "9"], 21, 5, (5, 1)) == 10          # charlie pays 1:1 whatever the natural ratio
    assert m.settle(10, FIVE, ["K", "9"]) == -10
    assert m.settle(10, FIVE, ["A", "K"], charlie=5) == -10
    assert m.settle(10, ["K", "Q", "6"], ["K", "Q", "5"], target=31) == 10
    assert m.settle(10, ["K", "Q", "5"], ["K", "Q", "5"], 31) == 0
    assert m.settle(10, ["A", "4"], ["5", "4", "6"], 15, payout=(3, 2)) == 15
    assert m.settle(0, ["A", "K"], ["9", "8"]) == 0
