"""Scoring for a five-dice game (Yahtzee-style), one score sheet per player."""
import itertools

CATEGORIES = ["ones", "twos", "threes", "fours", "fives", "sixes",
              "three_kind", "four_kind", "full_house", "small_straight", "large_straight", "yahtzee", "chance"]
UPPER = CATEGORIES[:6]


def _check(dice, wild=None):
    if len(dice) != 5 or any(not isinstance(d, int) or not 1 <= d <= 6 for d in dice):
        raise ValueError("need exactly five dice with faces 1..6: %r" % (dice,))
    if wild is not None and (not isinstance(wild, int) or not 1 <= wild <= 6):
        raise ValueError("wild must be None or a face 1..6")


def _counts(dice):
    return sorted((dice.count(v) for v in set(dice)), reverse=True)


def _has_run(dice, length):
    s = set(dice)
    return any(all(start + i in s for i in range(length)) for start in range(1, 8 - length))


def _score(category, dice):
    if category in UPPER:
        face = UPPER.index(category) + 1
        return face * dice.count(face)
    counts = _counts(dice)
    if category == "three_kind":
        return sum(dice) if counts[0] >= 3 else 0
    if category == "four_kind":
        return sum(dice) if counts[0] >= 4 else 0
    if category == "full_house":
        return 25 if counts == [3, 2] else 0
    if category == "small_straight":
        return 30 if _has_run(dice, 4) else 0
    if category == "large_straight":
        return 40 if _has_run(dice, 5) else 0
    if category == "yahtzee":
        return 50 if counts[0] == 5 else 0
    if category == "chance":
        return sum(dice)
    raise ValueError("unknown category: %r" % (category,))


def score(category, dice, wild=None):
    _check(dice, wild)
    dice = list(dice)
    if category not in CATEGORIES:
        raise ValueError("unknown category: %r" % (category,))
    if wild is None or wild not in dice:
        return _score(category, dice)
    fixed = [d for d in dice if d != wild]
    n_wild = len(dice) - len(fixed)
    return max(_score(category, fixed + list(a))
               for a in itertools.combinations_with_replacement(range(1, 7), n_wild))


def score_all(dice, wild=None):
    return {c: score(c, dice, wild) for c in CATEGORIES}


def best_category(dice, used=(), wild=None):
    """(category, score) with the highest score among categories not in `used`; ties -> CATEGORIES order.
    None when every category is used."""
    scores = score_all(dice, wild)
    free = [c for c in CATEGORIES if c not in used]
    if not free:
        return None
    best = max(free, key=lambda c: (scores[c], -CATEGORIES.index(c)))
    return best, scores[best]


def score_sheet(rolls, wild=None):
    """rolls: list of (category, dice), each category at most once.
    Upper bonus: +35 when the six upper categories played add up to 63 or more."""
    seen = set()
    upper = lower = 0
    for category, dice in rolls:
        if category in seen:
            raise ValueError("category used twice: %s" % category)
        seen.add(category)
        pts = score(category, dice, wild)
        if category in UPPER:
            upper += pts
        else:
            lower += pts
    bonus = 35 if upper >= 63 else 0
    return {"upper": upper, "bonus": bonus, "lower": lower, "total": upper + bonus + lower}
