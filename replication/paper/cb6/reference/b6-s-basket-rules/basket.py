"""Pairwise association rules (market basket) and simple recommendations."""
from collections import Counter
from fractions import Fraction
from itertools import permutations


def pair_rules(baskets, min_support, min_confidence):
    for v in (min_support, min_confidence):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1:
            raise ValueError("thresholds must be within 0..1")
    n = len(baskets)
    if n == 0:
        return []
    single = Counter()
    pair = Counter()
    for b in baskets:
        items = sorted(set(b))
        single.update(items)
        for x, y in permutations(items, 2):
            pair[(x, y)] += 1
    rules = []
    for (x, y), c in pair.items():
        support = Fraction(c, n)
        conf = Fraction(c, single[x])
        if c / n >= min_support and c / single[x] >= min_confidence:
            lift = conf / Fraction(single[y], n)
            rules.append((conf, support, x, y, lift))
    rules.sort(key=lambda r: (-r[0], -r[1], r[2], r[3]))
    return [
        {"lhs": x, "rhs": y, "support": round(float(s), 4), "confidence": round(float(cf), 4), "lift": round(float(l), 4)}
        for cf, s, x, y, l in rules
    ]


def recommend(rules, cart, k):
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be an int >= 0")
    have = set(cart)
    score = {}
    for r in rules:
        if r["lhs"] in have and r["rhs"] not in have:
            if r["rhs"] not in score or r["confidence"] > score[r["rhs"]]:
                score[r["rhs"]] = r["confidence"]
    ranked = sorted(score, key=lambda i: (-score[i], i))
    return ranked[:k]
