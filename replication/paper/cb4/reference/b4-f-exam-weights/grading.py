"""Student grading: pooled or weighted percentage and letter bands."""

BANDS = [(90, "A"), (80, "B"), (70, "C"), (60, "D")]


def _check(entry):
    if entry["max"] <= 0:
        raise ValueError("max must be > 0")
    if entry["score"] < 0 or entry["score"] > entry["max"]:
        raise ValueError("score out of range")


def letter(percent):
    for limit, name in BANDS:
        if percent >= limit:
            return name
    return "F"


def _check_weights(weights):
    for w in weights.values():
        if w < 0:
            raise ValueError("negative weight")


def student_percent(scores, weights=None):
    """Pooled (or weighted) percentage rounded to 2 decimals."""
    for s in scores:
        _check(s)
    if weights is None:
        total_max = sum(s["max"] for s in scores)
        if total_max == 0:
            return 0.0
        return round(100 * sum(s["score"] for s in scores) / total_max, 2)
    _check_weights(weights)
    sums = {}
    for s in scores:
        got, mx = sums.get(s["category"], (0, 0))
        sums[s["category"]] = (got + s["score"], mx + s["max"])
    num = 0.0
    den = 0.0
    for cat, (got, mx) in sums.items():
        if cat not in weights:
            continue
        num += weights[cat] * (100 * got / mx)
        den += weights[cat]
    if den == 0:
        return 0.0
    return round(num / den, 2)


def final_grade(scores, weights=None):
    pct = student_percent(scores, weights)
    return pct, letter(pct)


def class_report(students, weights=None):
    """students: {name: [entries]} -> rows sorted by percent desc, then name."""
    rows = []
    for name, scores in students.items():
        pct, let = final_grade(scores, weights)
        rows.append({"name": name, "percent": pct, "letter": let})
    rows.sort(key=lambda r: (-r["percent"], r["name"]))
    return rows


def class_average(students, weights=None):
    """Mean percent over students that have at least one entry."""
    pcts = [student_percent(s, weights) for s in students.values() if s]
    if not pcts:
        return 0.0
    return round(sum(pcts) / len(pcts), 2)
