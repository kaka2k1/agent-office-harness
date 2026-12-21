"""Dem phieu bau: moi ballot la list ten ung vien theo thu tu uu tien (dau tien = uu tien nhat)."""


def validity(ballot):
    """'blank' (rong) | 'spoiled' (ten lap lai) | 'valid'."""
    if not ballot:
        return "blank"
    if len(set(ballot)) != len(ballot):
        return "spoiled"
    return "valid"


def _weights(ballots, weights):
    if weights is None:
        return [1] * len(ballots)
    weights = list(weights)
    if len(weights) != len(ballots) or any(w < 0 for w in weights):
        raise ValueError("bad weights")
    return weights


def _effective(ballot, withdrawn):
    """Ung vien dau tien khong rut lui, hoac None neu het (exhausted)."""
    for c in ballot:
        if c not in withdrawn:
            return c
    return None


def count_ballots(ballots, withdrawn=()):
    withdrawn = set(withdrawn)
    res = {"valid": 0, "blank": 0, "spoiled": 0}
    exhausted = 0
    for b in ballots:
        v = validity(b)
        res[v] += 1
        if v == "valid" and _effective(b, withdrawn) is None:
            exhausted += 1
    if withdrawn:
        res["exhausted"] = exhausted
    return res


def tally(ballots, withdrawn=(), weights=None):
    """ung vien -> tong trong so phieu uu tien dau tien con hieu luc, khoa sap tang dan, chi ung vien co phieu."""
    withdrawn = set(withdrawn)
    ws = _weights(ballots, weights)
    counts = {}
    for b, w in zip(ballots, ws):
        if validity(b) != "valid":
            continue
        c = _effective(b, withdrawn)
        if c is not None:
            counts[c] = counts.get(c, 0) + w
    return {c: counts[c] for c in sorted(counts)}


def irv_rounds(ballots, withdrawn=(), weights=None):
    """Cac vong instant-runoff: list dict ung vien -> phieu (khoa sap tang dan)."""
    withdrawn = set(withdrawn)
    ws = _weights(ballots, weights)
    live = [(b, w) for b, w in zip(ballots, ws) if validity(b) == "valid"]
    remaining = {c for b, _ in live for c in b} - withdrawn
    rounds = []
    while remaining:
        votes = {c: 0 for c in sorted(remaining)}
        for b, w in live:
            c = next((x for x in b if x in remaining), None)
            if c is not None:
                votes[c] += w
        rounds.append(votes)
        total = sum(votes.values())
        if len(remaining) == 1 or any(v * 2 > total for v in votes.values()):
            break
        low = min(votes.values())
        loser = max(c for c in votes if votes[c] == low)
        remaining.discard(loser)
    return rounds


def winner(ballots, withdrawn=(), weights=None, method="plurality"):
    if method == "plurality":
        t = tally(ballots, withdrawn, weights)
        if not t:
            return None
        return min(t, key=lambda c: (-t[c], c))
    if method == "irv":
        rounds = irv_rounds(ballots, withdrawn, weights)
        if not rounds:
            return None
        last = rounds[-1]
        return min(last, key=lambda c: (-last[c], c))
    raise ValueError("unknown method %r" % (method,))


def _fmt(x):
    return str(int(x)) if x == int(x) else "%g" % x


def report(ballots, withdrawn=(), weights=None):
    """Moi ung vien mot dong '<ten>: <so phieu>' (so phieu giam, hoa thi ten tang), dong cuoi 'valid=.. blank=.. spoiled=..'."""
    t = tally(ballots, withdrawn, weights)
    lines = ["%s: %s" % (c, _fmt(t[c])) for c in sorted(t, key=lambda c: (-t[c], c))]
    s = count_ballots(ballots, withdrawn)
    last = "valid=%d blank=%d spoiled=%d" % (s["valid"], s["blank"], s["spoiled"])
    if "exhausted" in s:
        last += " exhausted=%d" % s["exhausted"]
    lines.append(last)
    return lines
