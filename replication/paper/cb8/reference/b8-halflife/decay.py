import math


def _check_hl(half_life):
    if not half_life > 0:
        raise ValueError("half_life must be > 0")


def remaining(n0, half_life, t):
    _check_hl(half_life)
    if t < 0 or n0 < 0:
        raise ValueError("t and n0 must be >= 0")
    return n0 * 0.5 ** (t / half_life)


def decay_constant(half_life):
    _check_hl(half_life)
    return math.log(2) / half_life


def activity(n_atoms, half_life):
    return decay_constant(half_life) * n_atoms


def mixture_activity(sources, t):
    total = 0.0
    for s in sources:
        total += activity(remaining(s["n0"], s["half_life"], t), s["half_life"])
    return total


def time_to_fraction(fraction, half_life):
    _check_hl(half_life)
    if not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0, 1]")
    if fraction == 1:
        return 0.0
    return half_life * math.log2(1.0 / fraction)


def half_life_from_two(n1, t1, n2, t2):
    if not (t2 > t1 and n1 > n2 > 0):
        raise ValueError("need t2 > t1 and n1 > n2 > 0")
    return (t2 - t1) * math.log(2) / math.log(n1 / n2)


def correct_counts(readings, half_life, background=0.0):
    _check_hl(half_life)
    if background < 0:
        raise ValueError("background must be >= 0")
    if not readings:
        return []
    t_ref = min(t for t, _ in readings)
    out = []
    for t, counts in readings:
        net = max(counts - background, 0.0)
        out.append(round(net * 2 ** ((t - t_ref) / half_life), 6))
    return out
