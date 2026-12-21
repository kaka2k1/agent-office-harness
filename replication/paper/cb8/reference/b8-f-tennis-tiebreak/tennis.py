"""Tennis scoring from a string of point winners: one character per point, 'A' or 'B'."""

NAMES = ["0", "15", "30", "40"]


def game_winner(a, b):
    """'A' / 'B' once a game is won (4+ points and a lead of 2), else None."""
    if a < 0 or b < 0:
        raise ValueError("negative points")
    if (a >= 4 or b >= 4) and abs(a - b) >= 2:
        return "A" if a > b else "B"
    return None


def game_score(a, b):
    """Display score of one game: '15-30', 'Deuce', 'Adv A', 'Game B' ..."""
    w = game_winner(a, b)
    if w:
        return "Game " + w
    if a >= 3 and b >= 3:
        if a == b:
            return "Deuce"
        return "Adv A" if a > b else "Adv B"
    return "%s-%s" % (NAMES[a], NAMES[b])


def _check(points):
    for ch in points:
        if ch not in "AB":
            raise ValueError("bad point %r" % ch)


def play_set(points, tiebreak_to=None):
    """Play points until the set is decided.

    Without tiebreak_to: advantage set (6 games with a lead of 2).
    With tiebreak_to=N: at 6-6 in games a tie-break is played to N points (lead of 2).
    """
    if tiebreak_to is not None and tiebreak_to < 1:
        raise ValueError("tiebreak_to must be >= 1")
    _check(points)
    ga = gb = pa = pb = 0
    used = 0
    in_tb = False
    for ch in points:
        used += 1
        if ch == "A":
            pa += 1
        else:
            pb += 1
        if in_tb:
            if max(pa, pb) >= tiebreak_to and abs(pa - pb) >= 2:
                w = "A" if pa > pb else "B"
                games = (7, 6) if w == "A" else (6, 7)
                return {"games": games, "winner": w, "used": used, "current": (0, 0),
                        "in_tiebreak": False, "tiebreak": (pa, pb)}
            continue
        w = game_winner(pa, pb)
        if w:
            if w == "A":
                ga += 1
            else:
                gb += 1
            pa = pb = 0
            if max(ga, gb) >= 6 and abs(ga - gb) >= 2:
                return {"games": (ga, gb), "winner": "A" if ga > gb else "B",
                        "used": used, "current": (0, 0),
                        "in_tiebreak": False, "tiebreak": None}
            if tiebreak_to is not None and ga == 6 and gb == 6:
                in_tb = True
    return {"games": (ga, gb), "winner": None, "used": used, "current": (pa, pb),
            "in_tiebreak": in_tb, "tiebreak": None}


def play_match(points, best_of=3, tiebreak_to=None, final_set_tiebreak=True):
    """Play sets until somebody has won best_of // 2 + 1 sets."""
    if best_of < 1 or best_of % 2 == 0:
        raise ValueError("best_of must be odd")
    if tiebreak_to is not None and tiebreak_to < 1:
        raise ValueError("tiebreak_to must be >= 1")
    _check(points)
    need = best_of // 2 + 1
    wins = {"A": 0, "B": 0}
    sets = []
    tbs = []
    pos = 0
    while True:
        deciding = wins["A"] == need - 1 and wins["B"] == need - 1
        tb = tiebreak_to if (final_set_tiebreak or not deciding) else None
        res = play_set(points[pos:], tb)
        pos += res["used"]
        if res["winner"] is None:
            return {"sets": sets, "tiebreaks": tbs, "winner": None,
                    "current_set": res["games"], "current": res["current"],
                    "in_tiebreak": res["in_tiebreak"]}
        sets.append(res["games"])
        tbs.append(res["tiebreak"])
        wins[res["winner"]] += 1
        if wins[res["winner"]] == need:
            if pos < len(points):
                raise ValueError("points after the end of the match")
            return {"sets": sets, "tiebreaks": tbs, "winner": res["winner"],
                    "current_set": (0, 0), "current": (0, 0), "in_tiebreak": False}


def scoreline(points, best_of=3, tiebreak_to=None, final_set_tiebreak=True):
    """'6-4 3-2 (30-15)' while playing, '6-4 3-6 7-5 | A wins' when over."""
    r = play_match(points, best_of, tiebreak_to, final_set_tiebreak)
    parts = []
    for s, tb in zip(r["sets"], r["tiebreaks"]):
        txt = "%d-%d" % s
        if tb is not None:
            txt += "(%d)" % min(tb)
        parts.append(txt)
    if r["winner"]:
        return " ".join(parts) + " | %s wins" % r["winner"]
    parts.append("%d-%d" % r["current_set"])
    line = " ".join(parts)
    if r["in_tiebreak"]:
        line += " (TB %d-%d)" % r["current"]
    elif r["current"] != (0, 0):
        line += " (%s)" % game_score(*r["current"])
    return line
