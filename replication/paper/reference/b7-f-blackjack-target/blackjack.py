"""Hand evaluation and settlement for a blackjack table (cards are rank strings, suits do not matter)."""

RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]


def card_value(rank):
    """Face value with an ace counted as 11."""
    if rank not in RANKS:
        raise ValueError("unknown card: %r" % (rank,))
    if rank == "A":
        return 11
    if rank in ("10", "J", "Q", "K"):
        return 10
    return int(rank)


def hand_value(hand, target=21):
    """Best total: aces count 11 while that does not bust `target`, else 1. A busted hand returns its lowest total."""
    total = sum(card_value(c) for c in hand)
    aces = sum(1 for c in hand if c == "A")
    while total > target and aces:
        total -= 10
        aces -= 1
    return total


def is_soft(hand, target=21):
    """True when an ace is still counted as 11 in the best total."""
    hard = sum(1 if c == "A" else card_value(c) for c in hand)
    return hand_value(hand, target) != hard


def is_bust(hand, target=21):
    return hand_value(hand, target) > target


def is_blackjack(hand, target=21):
    return len(hand) == 2 and hand_value(hand, target) == target


def dealer_should_hit(hand, target=21, hit_soft=False):
    """The dealer draws below target-4 and stands on target-4 (hits a soft one when hit_soft)."""
    stand = target - 4
    value = hand_value(hand, target)
    if value < stand:
        return True
    return value == stand and hit_soft and is_soft(hand, target)


def compare(player, dealer, target=21, charlie=None):
    """'player', 'dealer' or 'push'."""
    if charlie is not None and charlie < 3:
        raise ValueError("charlie must be None or >= 3")
    if is_bust(player, target):
        return "dealer"
    if is_bust(dealer, target):
        return "player"
    pb, db = is_blackjack(player, target), is_blackjack(dealer, target)
    if pb != db:
        return "player" if pb else "dealer"
    if charlie is not None and len(player) >= charlie and not pb:
        return "player"
    pv, dv = hand_value(player, target), hand_value(dealer, target)
    if pv == dv:
        return "push"
    return "player" if pv > dv else "dealer"


def settle(bet, player, dealer, target=21, charlie=None, payout=(3, 2)):
    """Net result for the player in the same unit as bet: a natural wins `payout` (rounded down), other wins 1:1."""
    num, den = payout
    if num < 1 or den < 1:
        raise ValueError("payout must be a pair of positive ints")
    result = compare(player, dealer, target, charlie)
    if result == "dealer":
        return -bet
    if result == "push":
        return 0
    return bet * num // den if is_blackjack(player, target) else bet
