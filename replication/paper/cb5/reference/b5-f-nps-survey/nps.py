"""Net Promoter Score helpers for survey responses (score 0..10)."""


def classify(score):
    """'promoter' (9-10), 'passive' (7-8) or 'detractor' (0-6). Only ints 0..10 are valid (bool is not)."""
    if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 10:
        raise ValueError("invalid score %r" % (score,))
    if score >= 9:
        return "promoter"
    if score >= 7:
        return "passive"
    return "detractor"


def _is_valid(score):
    try:
        classify(score)
    except ValueError:
        return False
    return True


def _prepare(scores, ignore_invalid):
    scores = list(scores)
    if not ignore_invalid:
        return scores, 0
    good = [s for s in scores if _is_valid(s)]
    return good, len(scores) - len(good)


def breakdown(scores, ignore_invalid=False):
    scores, _ = _prepare(scores, ignore_invalid)
    out = {"promoters": 0, "passives": 0, "detractors": 0}
    key = {"promoter": "promoters", "passive": "passives", "detractor": "detractors"}
    for s in scores:
        out[key[classify(s)]] += 1
    out["total"] = out["promoters"] + out["passives"] + out["detractors"]
    return out


def nps(scores, ignore_invalid=False):
    """(%promoters - %detractors) rounded to 1 decimal; None when there are no scores."""
    b = breakdown(scores, ignore_invalid)
    if b["total"] == 0:
        return None
    return round((b["promoters"] - b["detractors"]) * 100 / b["total"], 1)


def _groups(responses, ignore_invalid, exclude):
    exclude = set(exclude)
    groups = {}
    skipped = 0
    for r in responses:
        if r["segment"] in exclude:
            continue
        scores, bad = _prepare([r["score"]], ignore_invalid)
        skipped += bad
        groups.setdefault(r["segment"], []).extend(scores)
    return groups, skipped


def by_segment(responses, ignore_invalid=False, min_responses=0, exclude=()):
    """responses: list of {"segment", "score"}; NPS per segment, in order of first appearance."""
    if min_responses < 0:
        raise ValueError("negative min_responses")
    groups, _ = _groups(responses, ignore_invalid, exclude)
    return {seg: (nps(scores) if len(scores) >= min_responses else None) for seg, scores in groups.items()}


def report(responses, ignore_invalid=False, min_responses=0, exclude=()):
    if min_responses < 0:
        raise ValueError("negative min_responses")
    groups, skipped = _groups(responses, ignore_invalid, exclude)
    every = [s for scores in groups.values() for s in scores]
    return {
        "overall": nps(every) if len(every) >= min_responses else None,
        "segments": by_segment(responses, ignore_invalid, min_responses, exclude),
        "n": len(every),
        "skipped": skipped,
    }
