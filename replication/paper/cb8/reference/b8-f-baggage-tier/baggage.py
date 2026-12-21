"""Checked-baggage fees for an airline. Money is whole USD, weights are kg (int or float)."""
import math

FARES = {
    "basic": {"free_bags": 0, "max_kg": 23, "bag_fee": 35},
    "standard": {"free_bags": 1, "max_kg": 23, "bag_fee": 30},
    "flex": {"free_bags": 2, "max_kg": 32, "bag_fee": 25},
}
TIERS = {
    "silver": {"extra_bags": 1, "extra_kg": 0},
    "gold": {"extra_bags": 1, "extra_kg": 9},
}
OVERWEIGHT_RATE = 12     # USD per started kg above the weight limit
HARD_MAX_KG = 32         # no bag heavier than this is accepted


def _fare(fare):
    if fare not in FARES:
        raise ValueError("unknown fare %r" % (fare,))
    return FARES[fare]


def _tier(tier):
    if tier is None:
        return {"extra_bags": 0, "extra_kg": 0}
    if tier not in TIERS:
        raise ValueError("unknown tier %r" % (tier,))
    return TIERS[tier]


def free_bags(fare, tier=None):
    return _fare(fare)["free_bags"] + _tier(tier)["extra_bags"]


def max_kg(fare, tier=None):
    """Weight a bag may have before the overweight fee starts."""
    return min(_fare(fare)["max_kg"] + _tier(tier)["extra_kg"], HARD_MAX_KG)


def bag_fee(index, fare, tier=None):
    """Fee for the bag at 0-based position `index` in the list of checked bags."""
    f = _fare(fare)
    n_free = free_bags(fare, tier)
    if index < 0:
        raise ValueError("negative index")
    return 0 if index < n_free else f["bag_fee"]


def overweight_fee(weight, fare, tier=None):
    """OVERWEIGHT_RATE for every started kg above max_kg; > HARD_MAX_KG -> ValueError."""
    limit = max_kg(fare, tier)
    if weight <= 0 or weight > HARD_MAX_KG:
        raise ValueError("bad bag weight %r" % (weight,))
    if weight <= limit:
        return 0
    return OVERWEIGHT_RATE * int(math.ceil(weight - limit))


def trip_fee(bags, fare, tier=None):
    """bags: list of bag weights in the order they are checked in.

    Returns {"bag_fees": int, "overweight": int, "total": int}.
    """
    _fare(fare)
    _tier(tier)
    bag_total = 0
    over_total = 0
    for i, w in enumerate(bags):
        over_total += overweight_fee(w, fare, tier)
        bag_total += bag_fee(i, fare, tier)
    return {"bag_fees": bag_total, "overweight": over_total, "total": bag_total + over_total}


def describe(fare, tier=None):
    """'standard: 1 free bag, 23 kg, then $30' / 'standard/gold: 2 free bags, 32 kg, then $30'."""
    f = _fare(fare)
    n = free_bags(fare, tier)
    name = fare if tier is None else "%s/%s" % (fare, tier)
    return "%s: %d free bag%s, %d kg, then $%d" % (name, n, "" if n == 1 else "s", max_kg(fare, tier), f["bag_fee"])
